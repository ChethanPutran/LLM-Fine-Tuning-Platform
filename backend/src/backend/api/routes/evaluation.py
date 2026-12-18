# backend/api/routes/evaluation.py
"""Evaluation routes: create, run and inspect evaluation jobs."""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.api.models import ExecutionStatusResponse, JobCreationResponse, JobStatusResponse
from backend.controllers.evaluation_controller import EvaluationController
from backend.core.evaluation.config import EvaluationConfig
from backend.dependencies.controller import get_orchestrator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/evaluation", tags=["evaluation"])


def get_evaluation_controller(orchestrator: Any = Depends(get_orchestrator)) -> EvaluationController:
    return EvaluationController(orchestrator)


class StartEvaluationRequest(BaseModel):
    config: EvaluationConfig = Field(default_factory=EvaluationConfig)
    auto_execute: bool = False
    tags: list[str] = Field(default_factory=list)


@router.post("/add", response_model=JobCreationResponse)
async def create_evaluation_job(
    request: StartEvaluationRequest, controller: EvaluationController = Depends(get_evaluation_controller)
) -> JobCreationResponse:
    try:
        result = await controller.add_job(config=request.config, tags=request.tags, auto_execute=request.auto_execute)
        return JobCreationResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post("/execute/{job_id}", response_model=ExecutionStatusResponse)
async def execute_evaluation_job(job_id: str, controller: EvaluationController = Depends(get_evaluation_controller)) -> ExecutionStatusResponse:
    result = await controller.execute_job(job_id)
    if result.get("error"):
        raise HTTPException(status_code=404, detail=result["error"])
    return ExecutionStatusResponse(**result)


@router.get("/status/{job_id}", response_model=JobStatusResponse)
async def get_evaluation_status(job_id: str, controller: EvaluationController = Depends(get_evaluation_controller)) -> JobStatusResponse:
    status = await controller.get_job_status(job_id)
    if not status or status.get("error"):
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatusResponse(**status)
