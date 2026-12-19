"""Bundle export (d21 "Bundle"): preview, build, status and download of a project's ``.mwbundle``.

Exports act on the project in ``X-Project-Id`` and are visible only there. Import stays planned (ISS-0085).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse

from backend.api.schemas.bundles import BundleExport, BundleExportAccepted, BundleExportPreview, BundleExportRequest
from backend.core import auth
from backend.core.audit.events import annotate
from backend.core.bundles.service import (
    BundleError,
    BundleNotReadyError,
    BundleSource,
    choose,
    collect,
    exports,
    preview,
)
from backend.core.identity import Principal, get_identity_store
from backend.dependencies.controller import get_orchestrator

router = APIRouter(prefix="/bundles", tags=["bundles"])

MAX_RUN_RECORDS = 10000


async def _project(project_id: str) -> dict[str, str]:
    project = await get_identity_store().project(project_id)
    return {"id": project_id, "name": str(project["name"]) if project else project_id}


async def _sources(project_id: str) -> list[BundleSource]:
    runs: list[dict[str, Any]] = await get_orchestrator().list_executions_with_history(
        limit=MAX_RUN_RECORDS, project_id=project_id
    )
    return collect(project_id, runs)


def _not_found(exc: BundleError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get("/export-preview", response_model=BundleExportPreview)
async def export_preview(project_id: str = Depends(auth.current_project)) -> BundleExportPreview:
    """What an export of the project would hold: groups, items, sizes, per-item options and the file name."""
    project = await _project(project_id)
    return BundleExportPreview.model_validate(preview(project_id, project["name"], await _sources(project_id)))


@router.post("/exports", response_model=BundleExportAccepted, status_code=status.HTTP_202_ACCEPTED)
async def start_export(
    body: BundleExportRequest,
    request: Request,
    project_id: str = Depends(auth.current_project),
    principal: Principal = Depends(auth.current_principal),
) -> BundleExportAccepted:
    """Build the bundle with the chosen items. ``job_id`` is the export id: follow it with GET /bundles/exports/{id}."""
    project = await _project(project_id)
    sources = await _sources(project_id)
    try:
        selected = choose(sources, body.groups, [i.model_dump() for i in body.items])
    except BundleError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    file_name = body.file_name or preview(project_id, project["name"], [])["file_name"]
    record = exports.start(
        project,
        file_name,
        {"id": principal.user_id or principal.subject, "name": principal.name, "kind": "user"},
        selected,
    )
    annotate(
        request,
        resource_id=record["id"],
        resource_label=record["file_name"],
        summary=f"{record['file_name']} · {len(selected)} item(s)",
    )
    return BundleExportAccepted(job_id=record["id"], export_id=record["id"])


@router.get("/exports/{export_id}", response_model=BundleExport)
async def get_export(export_id: str, project_id: str = Depends(auth.current_project)) -> BundleExport:
    try:
        return BundleExport.model_validate(exports.get(export_id, project_id))
    except BundleError as exc:
        raise _not_found(exc) from exc


@router.get("/exports/{export_id}/download")
async def download_export(export_id: str, project_id: str = Depends(auth.current_project)) -> FileResponse:
    try:
        path, name = exports.file(export_id, project_id)
    except BundleNotReadyError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except BundleError as exc:
        raise _not_found(exc) from exc
    return FileResponse(path, media_type="application/octet-stream", filename=name)
