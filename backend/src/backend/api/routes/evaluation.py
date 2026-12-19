# backend/api/routes/evaluation.py
"""Evaluation routes: create, run and inspect evaluation jobs."""

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from backend.api.models import ExecutionStatusResponse, JobCreationResponse, JobStatusResponse
from backend.api.schemas.base import Page
from backend.api.schemas.evaluation import EvaluationMistake, EvaluationReport, EvaluationReportSummary
from backend.controllers.evaluation_controller import EvaluationController
from backend.core.engines.ml.evaluation.config import EvaluationConfig
from backend.core.features.evaluation.reports import EvaluationReports, ReportNotFoundError
from backend.core.features.reports import render_evaluation_report
from backend.core.tenancy.identity.auth import current_project
from backend.dependencies.controller import get_orchestrator
from backend.dependencies.ship import get_reports, page_offset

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


# ---------------------------------------------------------------- reports (d21 Evaluation)

THUMBNAIL_DEFAULT_SIDE = 128


@router.get("/reports", response_model=Page[EvaluationReportSummary])
async def list_reports(
    http_request: Request,
    model_uri: str | None = Query(None, description="Only reports of this model"),
    limit: int = Query(50, ge=1, le=500),
    cursor: str | None = Query(None),
    reports: EvaluationReports = Depends(get_reports),
) -> dict[str, Any]:
    """Evaluation reports of the current project, newest first."""
    offset = page_offset(cursor)
    found = await reports.list_reports(current_project(http_request), model_uri)
    more = offset + limit < len(found)
    return {"items": found[offset : offset + limit], "next_cursor": str(offset + limit) if more else None}


@router.get("/reports/{report_id}", response_model=EvaluationReport)
async def get_report(
    report_id: str,
    http_request: Request,
    compare_to: str | None = Query(None, description="Another report_id, or 'previous_version'"),
    reports: EvaluationReports = Depends(get_reports),
) -> dict[str, Any]:
    """The full report, with deltas against a baseline report when ``compare_to`` is given."""
    try:
        return await reports.get(current_project(http_request), report_id, compare_to)
    except ReportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get(
    "/reports/{report_id}/pdf",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
async def get_report_pdf(
    report_id: str, http_request: Request, reports: EvaluationReports = Depends(get_reports)
) -> Response:
    """The report as a PDF (rendered on request, not stored)."""
    try:
        report = await reports.get(current_project(http_request), report_id)
    except ReportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    pdf = await asyncio.to_thread(render_evaluation_report, report)
    filename = f"evaluation-{report_id[:8]}.pdf"
    return Response(
        content=pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/{report_id}/mistakes", response_model=Page[EvaluationMistake])
async def list_mistakes(
    report_id: str,
    http_request: Request,
    limit: int = Query(20, ge=1, le=500),
    cursor: str | None = Query(None),
    true_class: str | None = Query(None),
    predicted_class: str | None = Query(None),
    reports: EvaluationReports = Depends(get_reports),
) -> dict[str, Any]:
    """Wrong predictions of a classifier, most confident first."""
    try:
        items, following = await reports.mistakes(
            current_project(http_request), report_id, page_offset(cursor), limit, true_class, predicted_class
        )
    except ReportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"items": items, "next_cursor": str(following) if following is not None else None}


@router.get(
    "/reports/{report_id}/samples/{sample_id}/image",
    response_class=Response,
    responses={200: {"content": {"image/jpeg": {}}}},
)
async def get_sample_image(
    report_id: str,
    sample_id: str,
    http_request: Request,
    size: int = Query(THUMBNAIL_DEFAULT_SIDE, ge=16, le=512, description="Longest side in px"),
    reports: EvaluationReports = Depends(get_reports),
) -> Response:
    """A JPEG thumbnail of an evaluated image listed among the report's mistakes."""
    try:
        image = await reports.sample_image(current_project(http_request), report_id, sample_id, size)
    except ReportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(content=image, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})
