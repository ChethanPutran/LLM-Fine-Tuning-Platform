"""Ship area of the demo (opt-in, needs Docker): run a train-and-deploy pipeline, register the model, send the
container real requests and let the collector record them.

Everything here is made by the platform's own code paths: the run is a pipeline execution of the orchestrator, the
model image is built by the deployer, the metrics come from the container's own counters. Nothing is invented, so this
step needs a Docker daemon and several minutes (the first image build downloads torch).
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from backend.common.enums import JobPriority
from backend.controllers.pipeline_controller import PipelineController
from backend.core.deployment.deployments import Deployments
from backend.core.evaluation.reports import EvaluationReports
from backend.core.monitoring import MetricsCollector, MonitoringService, get_monitoring_store
from backend.core.registry.store import get_registry_store
from backend.core.workspace import definitions
from backend.core.workspace.store import get_workspace_store
from backend.dependencies.controller import get_orchestrator
from backend.seed.context import SeedContext
from backend.seed.project import DEPLOY_PIPELINE

logger = logging.getLogger(__name__)

PIPELINE_NAME = DEPLOY_PIPELINE
MODEL_NAME = "shapes-classifier"
RUN_TIMEOUT_SECONDS = 3600  # the first image build downloads torch
POLL_SECONDS = 5
FINISHED = {"completed", "failed", "cancelled", "stopped"}
IMAGES_PER_CLASS = 20
REQUEST_TIMEOUT_SECONDS = 60
COLUMN_GAP = 260
DEPLOY_SETTINGS = {
    "serving_framework": "docker",
    "replicas": 1,
    "require_api_key": False,
    "cpus": 1.0,
    "memory_limit": "2g",
}


class SeedDeploymentError(RuntimeError):
    """The demo deployment could not be made (Docker, the run or the container failed)."""


def train_and_deploy_document(base: dict[str, Any]) -> dict[str, Any]:
    """The sample pipeline's steps plus a deployment step fed by the training step."""
    nodes = [dict(n) for n in base["nodes"]]
    training = next(n for n in nodes if n["type"] == "training")
    deploy = {
        "id": "deployment-demo",
        "type": "deployment",
        "name": "Deployment",
        "settings": dict(DEPLOY_SETTINGS),
        "position": {"x": float(len(nodes) * COLUMN_GAP), "y": 0.0},
    }
    edges = [dict(e) for e in base["edges"]] + [{"source": training["id"], "target": deploy["id"]}]
    return {"nodes": [*nodes, deploy], "edges": edges}


async def _wait(orchestrator: Any, execution_id: str) -> dict[str, Any]:
    """The finished run's snapshot; SeedDeploymentError on a timeout."""
    waited = 0
    while waited <= RUN_TIMEOUT_SECONDS:
        snapshot = await orchestrator.execution_snapshot(execution_id)
        if snapshot and snapshot.get("status") in FINISHED:
            return dict(snapshot)
        await asyncio.sleep(POLL_SECONDS)
        waited += POLL_SECONDS
    raise SeedDeploymentError(f"The demo run {execution_id} did not finish in {RUN_TIMEOUT_SECONDS} s")


def _step(snapshot: dict[str, Any], step_type: str) -> dict[str, Any]:
    for step in snapshot.get("steps") or []:
        if step.get("type") == step_type:
            return dict(step)
    raise SeedDeploymentError(f"The demo run has no {step_type} step")


def _images(dataset_path: str) -> list[bytes]:
    """A few pictures of every class folder, interleaved so the traffic mixes the classes."""
    per_class = [
        [f.read_bytes() for f in sorted(d.iterdir())[:IMAGES_PER_CLASS] if f.is_file()]
        for d in sorted(Path(dataset_path).iterdir())
        if d.is_dir()
    ]
    return [image for group in zip(*per_class, strict=False) for image in group]


def _predict(endpoint: str, image: bytes) -> None:
    body = json.dumps({"images": [base64.b64encode(image).decode()], "top_k": 1}).encode()
    request = urllib.request.Request(
        f"{endpoint}/predict", data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:  # a model container we started
        response.read()


async def _send_traffic(endpoint: str, dataset_path: str) -> int:
    sent = 0
    for image in await asyncio.to_thread(_images, dataset_path):
        try:
            await asyncio.to_thread(_predict, endpoint, image)
            sent += 1
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            logger.warning("A demo request to %s failed: %s", endpoint, exc)
    return sent


async def seed_deployment(ctx: SeedContext) -> str:
    """Train, evaluate and deploy the demo model, register it, send traffic and collect metrics; returns the
    deployment id."""
    workspace = get_workspace_store()
    base = (await workspace.get_definition(ctx.project_id, ctx.pipeline_id))["document"]
    document = train_and_deploy_document(base)
    saved = await workspace.create_definition(ctx.project_id, PIPELINE_NAME, document, ctx.actor)
    ctx.count("pipelines")
    orchestrator = get_orchestrator()
    await orchestrator.start()
    try:
        started = await PipelineController(orchestrator).execute_pipeline_definition(
            pipeline_json=definitions.pipeline_json(PIPELINE_NAME, document),
            user_id=ctx.user_id,
            priority=JobPriority.NORMAL,
            project_id=ctx.project_id,
            pipeline_id=saved["id"],
        )
        execution_id = str(started["execution_id"])
        logger.info("Demo run %s started; the first image build can take several minutes", execution_id)
        snapshot = await _wait(orchestrator, execution_id)
        if snapshot.get("status") != "completed":
            failed = [f"{s.get('name')}: {s.get('error')}" for s in snapshot.get("steps") or [] if s.get("error")]
            raise SeedDeploymentError(f"The demo run ended {snapshot.get('status')}: {'; '.join(failed) or 'no error'}")
        ctx.count("runs")
        training, deploy = _step(snapshot, "model_training"), _step(snapshot, "model_deployment")
        await _register(ctx, training, execution_id)
        deployment_id = str(deploy["job_id"])
        await _collect(ctx, orchestrator, str(deploy["outputs"]["endpoint"]), deployment_id)
        return deployment_id
    finally:
        await orchestrator.stop()


async def _register(ctx: SeedContext, training: dict[str, Any], execution_id: str) -> None:
    registry = get_registry_store()
    await registry.create_model(
        ctx.project_id, MODEL_NAME, "image_classification", "Demo model trained on the shapes dataset", ctx.user_id
    )
    await registry.add_version(
        ctx.project_id,
        MODEL_NAME,
        str(training["outputs"]["model_path"]),
        stage="production",
        description="Trained and deployed by the demo",
        execution_id=execution_id,
        node_id=str(training["node_id"]),
        created_by=ctx.user_id,
    )
    ctx.count("registered_models")
    ctx.count("model_versions")


async def _collect(ctx: SeedContext, orchestrator: Any, endpoint: str, deployment_id: str) -> None:
    """Scrape once (the baseline), send traffic, scrape again: the second scrape files the requests as buckets."""
    run_store = orchestrator.run_store
    registry = get_registry_store()
    deployments = Deployments(run_store, registry)
    monitoring = get_monitoring_store()
    reports = EvaluationReports(run_store, registry)
    collector = MetricsCollector(deployments, reports, monitoring)
    await collector.collect_once()
    sent = await _send_traffic(endpoint, str(ctx.dataset["path"]))
    await collector.collect_once()
    ctx.count("predict_requests", sent)
    rules = await MonitoringService(monitoring, deployments, reports).rules(ctx.project_id, deployment_id)
    ctx.count("alert_rules", len(rules))
