"""Model import (d21 "ImportModel", ISS-0109): the sources, analysing a library model and importing it as a graph.

HTTP only: the work is in ``core/engines/model_import`` (built on the meta device; repository code is never run).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request

from backend.api.schemas.common import JobAccepted
from backend.api.schemas.model_import import ImportAnalyseRequest, ImportAnalysis, ImportRequest, ImportSource
from backend.core.engines.model_import import (
    AnalysisNotFoundError,
    ModelImportError,
    ModelImportService,
    RemoteCodeError,
    SourceUnavailableError,
)
from backend.core.engines.model_studio.store import GraphNotFoundError
from backend.core.tenancy.identity.auth import current_principal, current_project
from backend.dependencies.studio import get_model_import_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/model-studio", tags=["model-studio"])


def _error(exc: Exception) -> HTTPException:
    if isinstance(exc, AnalysisNotFoundError | GraphNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, SourceUnavailableError | RemoteCodeError):
        return HTTPException(status_code=422, detail=str(exc))
    return HTTPException(status_code=400, detail=str(exc))


@router.get("/import-sources", response_model=list[ImportSource])
async def list_import_sources(service: ModelImportService = Depends(get_model_import_service)) -> list[ImportSource]:
    """Import sources (tabs) and whether this server can use them."""
    return [ImportSource.model_validate(s) for s in service.sources()]


@router.post("/imports/analyses", response_model=ImportAnalysis)
async def analyse_model(
    body: ImportAnalyseRequest, request: Request, service: ModelImportService = Depends(get_model_import_service)
) -> ImportAnalysis:
    """Build the model on the meta device (config only, no weights) and map it to MGIR; kept for a day."""
    principal = current_principal(request)
    try:
        result = await service.analyse(
            current_project(request), body.model_dump(by_alias=True), principal.user_id or principal.subject
        )
    except (ModelImportError, AnalysisNotFoundError, GraphNotFoundError) as exc:
        raise _error(exc) from exc
    return ImportAnalysis.model_validate(result)


@router.post("/imports", response_model=JobAccepted, status_code=202)
async def import_model(
    body: ImportRequest, request: Request, service: ModelImportService = Depends(get_model_import_service)
) -> JobAccepted:
    """Start the import job: download the weights, create the graph, bind the weights (GET /jobs/{job_id})."""
    principal = current_principal(request)
    author = {"id": principal.user_id or principal.subject, "name": principal.name}
    try:
        accepted = await service.start_import(current_project(request), body.model_dump(by_alias=True), author)
    except (ModelImportError, AnalysisNotFoundError, GraphNotFoundError) as exc:
        raise _error(exc) from exc
    return JobAccepted.model_validate(accepted)
