"""Model Studio authoring helpers (d21 "TaskWizard" and "CodeView"): a template sized for a dataset, and edited
generated code read back into graph changes. HTTP only; the logic is in ``core/engines/model_studio``."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from backend.api.routes.model_studio import get_model_studio_controller
from backend.api.schemas.code_sync import CodeSyncRequest, CodeSyncResult
from backend.api.schemas.model_studio import InstantiatedModel, InstantiateModelTemplateRequest
from backend.controllers.model_studio_controller import ModelStudioController
from backend.core.engines.datasets.store import DatasetError
from backend.core.engines.model_studio.code_sync import CodeSyncConflictError, CodeSyncError
from backend.core.engines.model_studio.instantiate import TemplateFitError, TemplateNotFoundError
from backend.core.tenancy.identity.auth import current_project

router = APIRouter(prefix="/model-studio", tags=["model-studio"])


@router.post("/templates/{template_id}/instantiate", response_model=InstantiatedModel)
async def instantiate_template(
    template_id: str,
    body: InstantiateModelTemplateRequest,
    request: Request,
    controller: ModelStudioController = Depends(get_model_studio_controller),
) -> InstantiatedModel:
    """A graph package from a template sized for a dataset (head width, table inputs), validated; not saved."""
    try:
        result = await controller.instantiate_template(template_id, body.model_dump(), current_project(request))
    except (TemplateNotFoundError, DatasetError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except TemplateFitError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return InstantiatedModel.model_validate(result)


@router.post("/code-sync", response_model=CodeSyncResult)
async def sync_code(
    body: CodeSyncRequest, controller: ModelStudioController = Depends(get_model_studio_controller)
) -> CodeSyncResult:
    """Parse an edited model.py back into graph changes; code no component renders becomes custom-code nodes."""
    try:
        result = await controller.sync_code(body.model_dump())
    except CodeSyncConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except CodeSyncError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return CodeSyncResult.model_validate(result)
