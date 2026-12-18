"""ISS-0051: the per-stage ``DELETE .../jobs/{job_id}`` routes cancel a job instead of failing with AttributeError."""

from __future__ import annotations

import importlib
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.common.job_models import DeploymentJob


class _Orchestrator:
    def __init__(self) -> None:
        self.jobs: dict[UUID, Any] = {}
        self.removed: list[UUID] = []

    def get_job(self, job_id: UUID) -> Any:
        return self.jobs.get(job_id)

    async def remove_job(self, job_id: UUID) -> bool:
        self.removed.append(job_id)
        return True


STAGES = [
    ("deployment", "get_deployment_controller", "DeploymentController", "DELETE", "/deployment/jobs/{}"),
    ("optimization", "get_optimization_controller", "OptimizationController", "DELETE", "/optimization/jobs/{}"),
    ("finetuning", "get_training_controller", "TrainingController", "POST", "/finetuning/cancel/{}"),
    ("tokenization", "get_tokenization_controller", "TokenizationController", "DELETE", "/tokenization/jobs/{}"),
    ("preprocessing", "get_preprocessing_controller", "PreprocessingController", "DELETE", "/preprocessing/jobs/{}"),
    ("pipeline", "get_pipeline_controller", "PipelineController", "DELETE", "/pipelines/jobs/{}"),
]


@pytest.mark.parametrize(("module", "dependency", "controller", "method", "path"), STAGES)
def test_cancel_route_removes_a_known_job_and_refuses_an_unknown_one(
    module: str, dependency: str, controller: str, method: str, path: str
) -> None:
    from backend import controllers
    from backend.dependencies import controller as deps

    routes = importlib.import_module(f"backend.api.routes.{module}")
    controller_module = "training" if controller == "TrainingController" else module
    cls = getattr(importlib.import_module(f"{controllers.__name__}.{controller_module}_controller"), controller)
    orchestrator = _Orchestrator()
    job = DeploymentJob()
    orchestrator.jobs[job.job_id] = job
    app = FastAPI()
    app.include_router(routes.router)
    app.dependency_overrides[getattr(deps, dependency)] = lambda: cls(orchestrator)
    client = TestClient(app)

    response = client.request(method, path.format(job.job_id))
    assert response.status_code == 200, response.text
    assert orchestrator.removed == [job.job_id]
    assert client.request(method, path.format(uuid4())).status_code == 400
    assert client.request(method, path.format("not-a-uuid")).status_code == 400


@pytest.mark.asyncio
async def test_statistics_count_running_jobs(monkeypatch: pytest.MonkeyPatch) -> None:
    """ISS-0052: ``in_progress_jobs`` counted an always-empty dict against a string and was always 0."""
    from backend.common.enums import JobStatus
    from backend.core.pipeline_engine.orchestrator import PipelineOrchestrator

    orchestrator = PipelineOrchestrator.__new__(PipelineOrchestrator)
    running, done = DeploymentJob(), DeploymentJob()
    running.status, done.status = JobStatus.RUNNING, JobStatus.COMPLETED
    orchestrator._jobs = {running.job_id: running, done.job_id: done}
    orchestrator.active_jobs = {}
    orchestrator.active_executions = {}

    async def no_duration(user_id: str | None) -> float:
        return 0.0

    monkeypatch.setattr(orchestrator, "_calculate_average_duration", no_duration)
    stats = await orchestrator.get_statistics()
    assert stats["total_jobs"] == 2 and stats["in_progress_jobs"] == 1


@pytest.mark.asyncio
async def test_each_stage_lists_its_own_jobs_with_the_real_total() -> None:
    """ISS-0053: every stage's /jobs listed data collection jobs, paginated twice, and reported the page size as total."""
    from backend.common.job_models import DataCollectionJob, TokenizationJob, TrainingJob
    from backend.controllers.data_collection_controller import DataCollectionController
    from backend.controllers.pipeline_controller import PipelineController
    from backend.controllers.tokenization_controller import TokenizationController
    from backend.controllers.training_controller import TrainingController
    from backend.core.pipeline_engine.orchestrator import PipelineOrchestrator

    orchestrator = PipelineOrchestrator.__new__(PipelineOrchestrator)
    jobs = [TokenizationJob() for _ in range(5)] + [DataCollectionJob(), TrainingJob()]
    orchestrator._jobs = {job.job_id: job for job in jobs}

    page = await TokenizationController(orchestrator).list_jobs(limit=2, offset=2)
    assert page["total"] == 5 and len(page["jobs"]) == 2
    assert {j["job_type"].value for j in page["jobs"]} == {"tokenization"}
    collection = await DataCollectionController(orchestrator).list_jobs()
    assert [j["job_type"].value for j in collection["jobs"]] == ["data_collection"]
    finetuning = await TrainingController(orchestrator).list_jobs(job_type="finetuning")
    assert finetuning["total"] == 0  # the fine-tuning route asks for its own type
    assert (await PipelineController(orchestrator).list_jobs(limit=100))["total"] == 7
