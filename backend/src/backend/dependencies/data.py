"""Route dependencies of the data screens (labeling, data sources): the dataset store, the background job runner
and the services built on them. Tests replace them with ``app.dependency_overrides``."""

from __future__ import annotations

from typing import Any

from fastapi import Depends

from backend.core.engines.datasets.store import DatasetStore
from backend.core.features.data_sources import DataSourceService, get_data_source_store
from backend.core.features.labeling import LabelingService, get_labeling_store
from backend.core.platform.background_jobs import BackgroundJobs
from backend.core.platform.config import settings

_jobs: BackgroundJobs | None = None


async def _record_job(record: dict[str, Any]) -> None:
    """Keep a background job's record in the run store, so the Jobs routes list it."""
    from backend.dependencies.controller import get_orchestrator

    store = get_orchestrator().run_store
    if store is not None:
        await store.save_jobs([record])


def get_background_jobs() -> BackgroundJobs:
    global _jobs
    if _jobs is None:
        _jobs = BackgroundJobs(_record_job)
    return _jobs


async def shutdown_background_jobs() -> None:
    """Server shutdown: stop the running background jobs."""
    if _jobs is not None:
        await _jobs.shutdown()


def get_dataset_store() -> DatasetStore:
    return DatasetStore(settings.DATA_STORAGE_PATH / "uploads", settings.MAX_UPLOAD_MB * 2**20)


def get_labeling_service(
    datasets: DatasetStore = Depends(get_dataset_store), jobs: BackgroundJobs = Depends(get_background_jobs)
) -> LabelingService:
    return LabelingService(get_labeling_store(), datasets, jobs)


def get_data_source_service(
    datasets: DatasetStore = Depends(get_dataset_store), jobs: BackgroundJobs = Depends(get_background_jobs)
) -> DataSourceService:
    return DataSourceService(get_data_source_store(), datasets, jobs)
