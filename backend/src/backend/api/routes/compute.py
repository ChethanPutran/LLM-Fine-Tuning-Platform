"""The Compute screen (d21 "Compute"): executors, machines, utilisation history and the cross-project step queue.

Workspace-wide (``/compute/`` is not project-scoped) and for platform admins only. Costs and machine registration
stay planned (ISS-0083).
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query

from backend.api.schemas.compute import (
    COMPUTE_MACHINES_EXAMPLE,
    COMPUTE_QUEUE_EXAMPLE,
    COMPUTE_UTILIZATION_EXAMPLE,
    ComputeBackend,
    Machine,
    MachineUtilizationSeries,
    QueueEntry,
)
from backend.core import auth
from backend.core.compute import service
from backend.core.compute.samples import get_sample_store
from backend.core.identity import Principal, get_identity_store
from backend.dependencies.controller import get_orchestrator

router = APIRouter(prefix="/compute", tags=["compute"])

MAX_HOURS = 168


def _example(value: object) -> dict[int | str, dict[str, object]]:
    return {200: {"content": {"application/json": {"example": value}}}}


@router.get("/backends", response_model=list[ComputeBackend])
async def compute_backends(principal: Principal = Depends(auth.current_principal)) -> list[ComputeBackend]:
    """The executors: the one ORCHESTRATION_BACKEND selects is active; planned ones are 'coming_soon'."""
    auth.require(principal, "admin")
    return [ComputeBackend.model_validate(b) for b in service.backends()]


@router.get("/machines", response_model=list[Machine], responses=_example(COMPUTE_MACHINES_EXAMPLE))
async def compute_machines(principal: Principal = Depends(auth.current_principal)) -> list[Machine]:
    """Machines that run steps, with hardware, heartbeat state and current utilisation."""
    auth.require(principal, "admin")
    return [Machine.model_validate(m) for m in await service.machines(get_orchestrator())]


@router.get(
    "/utilization", response_model=list[MachineUtilizationSeries], responses=_example(COMPUTE_UTILIZATION_EXAMPLE)
)
async def compute_utilization(
    metric: Literal["gpu", "cpu", "memory", "vram"] = Query("gpu"),
    hours: int = Query(24, ge=1, le=MAX_HOURS),
    principal: Principal = Depends(auth.current_principal),
) -> list[MachineUtilizationSeries]:
    """Per-machine samples (one every 5 minutes, kept 7 days); machines without the metric are left out."""
    auth.require(principal, "admin")
    series = await get_sample_store().series(metric, hours)
    return [MachineUtilizationSeries.model_validate(s) for s in series]


@router.get("/queue", response_model=list[QueueEntry], responses=_example(COMPUTE_QUEUE_EXAMPLE))
async def compute_queue(principal: Principal = Depends(auth.current_principal)) -> list[QueueEntry]:
    """Steps of live runs in every project that are running, paused or waiting, with their memory reservation."""
    auth.require(principal, "admin")
    names = {p["id"]: p["name"] for p in await get_identity_store().projects_for(principal)}
    return [QueueEntry.model_validate(e) for e in service.queue(get_orchestrator(), names)]
