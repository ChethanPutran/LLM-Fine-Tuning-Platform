"""Route dependencies of the data-pipeline screens: the service over its stores, and the build controller."""

from __future__ import annotations

from pathlib import Path

from fastapi import Depends

from backend.controllers.data_pipeline_controller import DataPipelineController
from backend.core.engines.datasets.store import default_dataset_store
from backend.core.features.data_pipelines import DataPipelineService, get_preview_store
from backend.core.features.workspace.store import get_workspace_store
from backend.core.pipeline.engine.orchestrator import PipelineOrchestrator
from backend.dependencies.controller import get_orchestrator


def get_data_pipeline_service() -> DataPipelineService:
    from backend.core.platform.config import settings

    return DataPipelineService(
        get_workspace_store(), get_preview_store(), default_dataset_store(), Path(settings.TEMP_PATH) / "previews"
    )


def get_data_pipeline_controller(
    orchestrator: PipelineOrchestrator = Depends(get_orchestrator),
) -> DataPipelineController:
    return DataPipelineController(orchestrator)
