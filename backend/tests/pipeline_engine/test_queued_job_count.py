"""The settings resource view counts queued jobs from the executor's queue (ISS-0055)."""

from __future__ import annotations

import pytest

from backend.controllers.settings_controller import SettingsController
from backend.core.pipeline.execution.job_queue import JobQueue


class _Executor:
    def __init__(self) -> None:
        self.job_queue = JobQueue()


class _Orchestrator:
    def __init__(self) -> None:
        self.async_executor = _Executor()

    async def queued_job_count(self) -> int:
        return await self.async_executor.job_queue.get_queue_size()


@pytest.mark.asyncio
async def test_resource_usage_reports_the_queue_size(monkeypatch: pytest.MonkeyPatch) -> None:
    import psutil

    monkeypatch.setattr(psutil, "cpu_percent", lambda interval=None, percpu=False: [1.0] if percpu else 1.0)
    controller = SettingsController.__new__(SettingsController)  # skip the settings-file setup
    monkeypatch.setattr(controller, "orchestrator", _Orchestrator(), raising=False)
    usage = await controller.get_resource_usage()
    assert usage["queued_jobs"] == 0


def test_the_orchestrator_counts_its_executor_queue() -> None:
    from backend.core.pipeline.engine.orchestrator import PipelineOrchestrator

    assert callable(PipelineOrchestrator.queued_job_count)
    assert not hasattr(PipelineOrchestrator, "get_queued_jobs")
