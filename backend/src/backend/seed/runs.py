"""Running a pipeline document of the demo project through the orchestrator and waiting for it."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from backend.common.enums import JobPriority
from backend.controllers.pipeline_controller import PipelineController
from backend.core.features.workspace import definitions
from backend.seed.context import SeedContext

logger = logging.getLogger(__name__)

RUN_TIMEOUT_SECONDS = 3600  # the first image build downloads torch
POLL_SECONDS = 5
FINISHED = {"completed", "failed", "cancelled", "stopped"}


class SeedRunError(RuntimeError):
    """A demo run (or the Docker work after it) did not finish or failed."""


async def wait(orchestrator: Any, execution_id: str) -> dict[str, Any]:
    """The finished run's snapshot; SeedRunError on a timeout."""
    waited = 0
    while waited <= RUN_TIMEOUT_SECONDS:
        snapshot = await orchestrator.execution_snapshot(execution_id)
        if snapshot and snapshot.get("status") in FINISHED:
            return dict(snapshot)
        await asyncio.sleep(POLL_SECONDS)
        waited += POLL_SECONDS
    raise SeedRunError(f"The demo run {execution_id} did not finish in {RUN_TIMEOUT_SECONDS} s")


def step(snapshot: dict[str, Any], step_type: str) -> dict[str, Any]:
    for found in snapshot.get("steps") or []:
        if found.get("type") == step_type:
            return dict(found)
    raise SeedRunError(f"The demo run has no {step_type} step")


async def run_document(
    orchestrator: Any, ctx: SeedContext, name: str, document: dict[str, Any], pipeline_id: str
) -> tuple[str, dict[str, Any]]:
    """Start the saved pipeline and wait for it; (execution id, snapshot). Raises SeedRunError unless it completed."""
    started = await PipelineController(orchestrator).execute_pipeline_definition(
        pipeline_json=definitions.pipeline_json(name, document),
        user_id=ctx.user_id,
        priority=JobPriority.NORMAL,
        project_id=ctx.project_id,
        pipeline_id=pipeline_id,
    )
    execution_id = str(started["execution_id"])
    logger.info("Demo run %s (%s) started; the first image build can take several minutes", execution_id, name)
    snapshot = await wait(orchestrator, execution_id)
    if snapshot.get("status") != "completed":
        failed = [f"{s.get('name')}: {s.get('error')}" for s in snapshot.get("steps") or [] if s.get("error")]
        raise SeedRunError(f"The demo run {name!r} ended {snapshot.get('status')}: {'; '.join(failed) or 'no error'}")
    ctx.count("runs")
    return execution_id, snapshot
