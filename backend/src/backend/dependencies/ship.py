"""Route dependencies of the evaluate-and-ship screens: the run store and the services built on it."""

from __future__ import annotations

from fastapi import Depends, HTTPException, status

from backend.core.deployment.deployments import Deployments
from backend.core.evaluation.reports import EvaluationReports
from backend.core.inference.jobs import BatchJobs
from backend.core.pipeline_engine.run_store import RunStore
from backend.core.registry.service import ModelRegistry
from backend.core.registry.store import RegistryStore, get_registry_store


def get_run_store() -> RunStore:
    from backend.dependencies.controller import get_orchestrator

    store = get_orchestrator().run_store
    if store is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Run history is unavailable (the run store did not start; see the server log)",
        )
    return store


def get_registry() -> RegistryStore:
    return get_registry_store()


def get_reports(
    run_store: RunStore = Depends(get_run_store), registry: RegistryStore = Depends(get_registry)
) -> EvaluationReports:
    return EvaluationReports(run_store, registry)


def get_model_registry(
    run_store: RunStore = Depends(get_run_store),
    registry: RegistryStore = Depends(get_registry),
    reports: EvaluationReports = Depends(get_reports),
) -> ModelRegistry:
    return ModelRegistry(run_store, registry, reports)


def get_deployments(
    run_store: RunStore = Depends(get_run_store), registry: RegistryStore = Depends(get_registry)
) -> Deployments:
    return Deployments(run_store, registry)


def get_batch_jobs(
    run_store: RunStore = Depends(get_run_store), registry: RegistryStore = Depends(get_registry)
) -> BatchJobs:
    return BatchJobs(run_store, registry)


def page_offset(cursor: str | None) -> int:
    """The position a page cursor stands for (these lists page by offset; the cursor is opaque to clients)."""
    if not cursor:
        return 0
    if not cursor.isdigit():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid cursor")
    return int(cursor)
