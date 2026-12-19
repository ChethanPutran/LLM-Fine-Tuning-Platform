"""Checkpoint retention (d21 "Checkpoints" Retention dialog): the current project's policy, applied to its training
steps' checkpoints (``core/features/checkpoints``)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from backend.api.schemas.checkpoints import CheckpointRetentionPolicy
from backend.core.features.checkpoints.service import CheckpointService, RetentionPolicyError
from backend.core.tenancy.identity.auth import current_principal, current_project
from backend.dependencies.training import get_checkpoint_service

router = APIRouter(prefix="/checkpoints", tags=["checkpoints"])


@router.get("/retention", response_model=CheckpointRetentionPolicy)
async def get_retention(
    request: Request, service: CheckpointService = Depends(get_checkpoint_service)
) -> dict[str, Any]:
    """The project's retention policy; without a saved one, nothing is kept once a step completes. No checkpoint
    quota exists, so ``quota_bytes`` is null."""
    return await service.retention(current_project(request))


@router.put("/retention", response_model=CheckpointRetentionPolicy)
async def put_retention(
    body: CheckpointRetentionPolicy, request: Request, service: CheckpointService = Depends(get_checkpoint_service)
) -> dict[str, Any]:
    """Save the project's policy; training steps that start afterwards keep the best ``keep_best`` checkpoints by
    ``metric`` (and the newest with ``keep_last``) and prune the rest."""
    try:
        return await service.set_retention(current_project(request), body.model_dump(), current_principal(request).name)
    except RetentionPolicyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
