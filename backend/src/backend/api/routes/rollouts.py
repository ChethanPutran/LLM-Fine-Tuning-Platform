"""Rollout routes (d21 Rollout): start a staged rollout of a newer model version, list and view it, control it.

Contracts: ``api/schemas/rollouts.py``. Logic: ``core/features/rollouts``.
"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from backend.api.schemas.base import Page
from backend.api.schemas.rollouts import ROLLOUTS_EXAMPLE, Rollout, RolloutCreate, RolloutSeries, RolloutSummary
from backend.core.features.deployment.deployments import DeploymentNotFoundError
from backend.core.features.rollouts import RolloutConflictError, RolloutError, RolloutNotFoundError, RolloutService
from backend.core.tenancy.identity.auth import current_principal, current_project
from backend.dependencies.ship import get_rollouts, page_offset

router = APIRouter(tags=["rollouts"])


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, (DeploymentNotFoundError, RolloutNotFoundError)):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, RolloutConflictError):
        return HTTPException(status_code=409, detail=str(exc))
    return HTTPException(status_code=400, detail=str(exc))


@router.post("/deployment/deployments/{deployment_id}/rollouts", response_model=Rollout, status_code=202)
async def start_rollout(
    deployment_id: str,
    body: RolloutCreate,
    http_request: Request,
    rollouts: RolloutService = Depends(get_rollouts),
) -> dict[str, Any]:
    """Start a rollout of a candidate version onto the deployment; the candidate container starts in the background."""
    request = body.model_dump()
    try:
        return await rollouts.create(
            current_project(http_request), deployment_id, request, current_principal(http_request).name
        )
    except (DeploymentNotFoundError, RolloutError) as exc:
        raise _error(exc) from exc


@router.get(
    "/deployment/deployments/{deployment_id}/rollouts",
    response_model=Page[RolloutSummary],
    responses={200: {"content": {"application/json": {"example": ROLLOUTS_EXAMPLE}}}},
)
async def list_rollouts(
    deployment_id: str,
    http_request: Request,
    limit: int = Query(20, ge=1, le=200),
    cursor: str | None = Query(None),
    rollouts: RolloutService = Depends(get_rollouts),
) -> dict[str, Any]:
    """Rollouts of a deployment, the active one first, then newest."""
    offset = page_offset(cursor)
    try:
        items, more = await rollouts.page(current_project(http_request), deployment_id, offset, limit)
    except DeploymentNotFoundError as exc:
        raise _error(exc) from exc
    return {"items": items, "next_cursor": str(offset + limit) if more else None}


@router.get("/rollouts/{rollout_id}", response_model=Rollout)
async def get_rollout(
    rollout_id: str, http_request: Request, rollouts: RolloutService = Depends(get_rollouts)
) -> dict[str, Any]:
    """One rollout: split, stages, guardrails and comparison tiles."""
    try:
        return await rollouts.get(current_project(http_request), rollout_id)
    except RolloutNotFoundError as exc:
        raise _error(exc) from exc


@router.get("/rollouts/{rollout_id}/metrics", response_model=RolloutSeries)
async def get_rollout_metrics(
    rollout_id: str,
    http_request: Request,
    metric: Literal["latency_p95_ms", "latency_p50_ms", "error_rate"] = Query("latency_p95_ms"),
    rollouts: RolloutService = Depends(get_rollouts),
) -> dict[str, Any]:
    """Per-version series of a metric since the rollout started."""
    try:
        return await rollouts.series(current_project(http_request), rollout_id, metric)
    except (RolloutNotFoundError, RolloutError) as exc:
        raise _error(exc) from exc


@router.post("/rollouts/{rollout_id}/{action}", response_model=Rollout)
async def control_rollout(
    rollout_id: str,
    action: Literal["pause", "resume", "promote", "rollback"],
    http_request: Request,
    rollouts: RolloutService = Depends(get_rollouts),
) -> dict[str, Any]:
    """pause | resume | promote (advance to the next stage now) | rollback."""
    try:
        return await rollouts.control(current_project(http_request), rollout_id, action)
    except (RolloutNotFoundError, RolloutError) as exc:
        raise _error(exc) from exc
