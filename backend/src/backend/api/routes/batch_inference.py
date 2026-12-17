"""Batch inference jobs: run a stored model over a dataset (``/batch-inference``)."""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.api.models import (
    ExecutionStatusResponse,
    JobCreationResponse,
    JobStatusResponse,
)
from backend.controllers.batch_inference_controller import BatchInferenceController
from backend.core.inference.config import BatchInferenceConfig
from backend.dependencies.controller import get_orchestrator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/batch-inference", tags=["batch-inference"])


def get_batch_inference_controller(
    orchestrator: Any = Depends(get_orchestrator),
) -> BatchInferenceController:
    return BatchInferenceController(orchestrator)


class StartBatchInferenceRequest(BaseModel):
    config: BatchInferenceConfig = Field(default_factory=BatchInferenceConfig)
    auto_execute: bool = False
    tags: list[str] = Field(default_factory=list)


@router.post("/add", response_model=JobCreationResponse)
async def create_batch_inference_job(
    request: StartBatchInferenceRequest,
    controller: BatchInferenceController = Depends(get_batch_inference_controller),
) -> JobCreationResponse:
    try:
        result = await controller.add_job(
            config=request.config, tags=request.tags, auto_execute=request.auto_execute
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return JobCreationResponse(**result)


@router.post("/execute/{job_id}", response_model=ExecutionStatusResponse)
async def execute_batch_inference_job(
    job_id: str,
    controller: BatchInferenceController = Depends(get_batch_inference_controller),
) -> ExecutionStatusResponse:
    result = await controller.execute_job(job_id)
    if result.get("error"):
        raise HTTPException(status_code=404, detail=result["error"])
    return ExecutionStatusResponse(**result)


@router.get("/status/{job_id}", response_model=JobStatusResponse)
async def get_batch_inference_status(
    job_id: str,
    controller: BatchInferenceController = Depends(get_batch_inference_controller),
) -> JobStatusResponse:
    status = await controller.get_job_status(job_id)
    if not status or status.get("error"):
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatusResponse(**status)
