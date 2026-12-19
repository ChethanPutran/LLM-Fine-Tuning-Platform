"""Model Graph steps: pin a saved Model Studio graph revision (``/model-graph-steps``)."""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.api.models import (
    ExecutionStatusResponse,
    JobCreationResponse,
    JobStatusResponse,
)
from backend.controllers.model_graph_controller import ModelGraphController
from backend.core.engines.model_studio.config import ModelGraphStageConfig
from backend.dependencies.controller import get_orchestrator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/model-graph-steps", tags=["model-graph-steps"])


def get_model_graph_controller(
    orchestrator: Any = Depends(get_orchestrator),
) -> ModelGraphController:
    return ModelGraphController(orchestrator)


class StartModelGraphRequest(BaseModel):
    config: ModelGraphStageConfig = Field(default_factory=ModelGraphStageConfig)
    auto_execute: bool = False
    tags: list[str] = Field(default_factory=list)


@router.post("/add", response_model=JobCreationResponse)
async def create_model_graph_job(
    request: StartModelGraphRequest,
    controller: ModelGraphController = Depends(get_model_graph_controller),
) -> JobCreationResponse:
    try:
        result = await controller.add_job(config=request.config, tags=request.tags, auto_execute=request.auto_execute)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return JobCreationResponse(**result)


@router.post("/execute/{job_id}", response_model=ExecutionStatusResponse)
async def execute_model_graph_job(
    job_id: str,
    controller: ModelGraphController = Depends(get_model_graph_controller),
) -> ExecutionStatusResponse:
    result = await controller.execute_job(job_id)
    if result.get("error"):
        raise HTTPException(status_code=404, detail=result["error"])
    return ExecutionStatusResponse(**result)


@router.get("/status/{job_id}", response_model=JobStatusResponse)
async def get_model_graph_status(
    job_id: str,
    controller: ModelGraphController = Depends(get_model_graph_controller),
) -> JobStatusResponse:
    status = await controller.get_job_status(job_id)
    if not status or status.get("error"):
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatusResponse(**status)
