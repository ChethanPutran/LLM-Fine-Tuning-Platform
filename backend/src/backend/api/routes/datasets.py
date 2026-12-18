"""Dataset uploads: POST /datasets/upload, GET /datasets, GET /datasets/{id}/details, DELETE /datasets/{id}."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, Field, model_validator

from backend.controllers.dataset_controller import DatasetController
from backend.core.auth import current_project
from backend.core.datasets.store import KIND_LABELS, KIND_SHORT_LABELS, DatasetError, DatasetTooLargeError

router = APIRouter(prefix="/datasets", tags=["datasets"])
_controller: DatasetController | None = None


def get_dataset_controller() -> DatasetController:
    global _controller  # one controller per process; settings are read on first use
    if _controller is None:
        _controller = DatasetController()
    return _controller


class Dataset(BaseModel):
    id: str
    name: str = Field(..., description="Uploaded file name")
    path: str = Field(..., description="Server path to give a pipeline stage as its input")
    kind: Literal["table", "time_series", "text", "image_folder", "folder", "file"]
    kind_label: str = Field("", description="Display name of kind (filled in from kind)")
    kind_short_label: str = Field("", description="The kind in a word, for lists ('Images'; filled in from kind)")
    title: str = Field("", description="The name without its file extension, for lists (filled in from name)")
    version: str | None = Field(
        None, description="'v3': uploads of the same file name in a project are versions of one dataset, oldest v1"
    )
    size_bytes: int
    files: int
    created_at: float
    project_id: str = Field("default", description="The project the dataset belongs to")

    @model_validator(mode="after")
    def _fill_kind_label(self) -> Dataset:
        self.kind_label = KIND_LABELS[self.kind]
        self.kind_short_label = KIND_SHORT_LABELS[self.kind]
        self.title = self.name.rsplit(".", 1)[0] if "." in self.name.strip(".") else self.name
        return self


@router.post("/upload", response_model=Dataset, status_code=201)
async def upload_dataset(
    request: Request,
    file: UploadFile = File(..., description="CSV, Parquet, JSONL, JSON, TXT, or a ZIP (e.g. an image folder)"),
    controller: DatasetController = Depends(get_dataset_controller),
) -> Dataset:
    try:
        return Dataset(**await controller.upload(file, current_project(request)))
    except DatasetTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except DatasetError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("", response_model=list[Dataset])
async def list_datasets(
    request: Request, controller: DatasetController = Depends(get_dataset_controller)
) -> list[Dataset]:
    """The current project's datasets (``X-Project-Id``), newest first."""
    return [Dataset(**m) for m in await controller.list(current_project(request))]


@router.get("/{dataset_id}/details")
async def dataset_details(
    dataset_id: str, request: Request, controller: DatasetController = Depends(get_dataset_controller)
) -> dict[str, Any]:
    """A dataset of the current project with its files and the first records of a text file."""
    try:
        return await controller.details(dataset_id, current_project(request))
    except DatasetError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/{dataset_id}", status_code=204)
async def delete_dataset(
    dataset_id: str, request: Request, controller: DatasetController = Depends(get_dataset_controller)
) -> Response:
    try:
        await controller.delete(dataset_id, current_project(request))
    except DatasetError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(status_code=204)
