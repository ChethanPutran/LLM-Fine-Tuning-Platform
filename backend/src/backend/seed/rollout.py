"""Rollout area of the demo (part of ``--deploy``): a second model version and a canary rollout to it.

The second version is a real retraining of the demo pipeline. The rollout is made by the rollout service, which starts
the candidate in its own container; the demo then rolls it back, so the deployment keeps serving the first version and
the project has a finished rollout record (and no candidate container left running).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from backend.core.features.deployment.deployments import Deployments
from backend.core.features.monitoring import get_monitoring_store
from backend.core.features.registry.store import get_registry_store
from backend.core.features.rollouts import RolloutEngine, RolloutService, get_rollout_store
from backend.core.features.rollouts.traffic import DockerTraffic
from backend.seed.context import MODEL_NAME, SeedContext
from backend.seed.runs import POLL_SECONDS, SeedRunError, run_document, step

logger = logging.getLogger(__name__)

CANDIDATE_START_TIMEOUT_SECONDS = 900
ROLLOUT_REQUEST = {"strategy": "canary"}


async def _second_version(ctx: SeedContext, orchestrator: Any) -> int:
    """Retrain the demo pipeline and register the result as the next version of the model (stage: staging)."""
    from backend.core.features.workspace.store import get_workspace_store

    saved = await get_workspace_store().get_definition(ctx.project_id, ctx.pipeline_id)
    execution_id, snapshot = await run_document(
        orchestrator, ctx, "Shapes: retrain", saved["document"], ctx.pipeline_id
    )
    training = step(snapshot, "model_training")
    version = await get_registry_store().add_version(
        ctx.project_id,
        MODEL_NAME,
        str(training["outputs"]["model_path"]),
        stage="staging",
        description="Retrained by the demo, the candidate of its rollout",
        execution_id=execution_id,
        node_id=str(training["node_id"]),
        created_by=ctx.user_id,
    )
    ctx.count("model_versions")
    return int(version["version"])


async def _wait_for_candidate(service: RolloutService, project_id: str, rollout_id: str) -> None:
    waited = 0
    while waited <= CANDIDATE_START_TIMEOUT_SECONDS:
        rollout = await service.store.get(rollout_id, project_id)
        if rollout["status"] == "failed":
            note = (rollout["stages"][0].get("note") if rollout.get("stages") else None) or "no reason recorded"
            raise SeedRunError(f"The rollout's candidate did not start: {note}")
        if rollout["stages"][0]["status"] == "current":
            return
        await asyncio.sleep(POLL_SECONDS)
        waited += POLL_SECONDS
    raise SeedRunError(f"The rollout's candidate did not start in {CANDIDATE_START_TIMEOUT_SECONDS} s")


async def seed_rollout(ctx: SeedContext, orchestrator: Any, deployment_id: str) -> None:
    """A second version, a canary rollout to it, and its rollback."""
    candidate = await _second_version(ctx, orchestrator)
    registry, monitoring, store = get_registry_store(), get_monitoring_store(), get_rollout_store()
    deployments = Deployments(orchestrator.run_store, registry)
    traffic = DockerTraffic(deployments)
    engine = RolloutEngine(store, deployments, registry, monitoring, traffic)
    service = RolloutService(store, engine, deployments, registry, monitoring, traffic)
    view = await service.create(
        ctx.project_id, deployment_id, {**ROLLOUT_REQUEST, "candidate_version": candidate}, ctx.user_id
    )
    rollout_id = str(view["summary"]["rollout_id"])
    await _wait_for_candidate(service, ctx.project_id, rollout_id)
    await service.control(ctx.project_id, rollout_id, "rollback")
    ctx.count("rollouts")
    logger.info("Demo rollout %s of v%s made and rolled back", rollout_id, candidate)
