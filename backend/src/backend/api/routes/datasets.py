"""Dataset uploads: POST /datasets/upload, GET /datasets, DELETE /datasets/{id}."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field

from backend.controllers.dataset_controller import DatasetController
from backend.core.datasets.store import DatasetError, DatasetTooLargeError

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
    kind: Literal["table", "text", "image_folder", "folder", "file"]
    size_bytes: int
    files: int
    created_at: float


@router.post("/upload", response_model=Dataset, status_code=201)
async def upload_dataset(
    file: UploadFile = File(..., description="CSV, Parquet, JSONL, JSON, TXT, or a ZIP (e.g. an image folder)"),
    controller: DatasetController = Depends(get_dataset_controller),
) -> Dataset:
    try:
        return Dataset(**await controller.upload(file))
    except DatasetTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except DatasetError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("", response_model=list[Dataset])
async def list_datasets(controller: DatasetController = Depends(get_dataset_controller)) -> list[Dataset]:
    return [Dataset(**m) for m in await controller.list()]


@router.delete("/{dataset_id}", status_code=204)
async def delete_dataset(dataset_id: str, controller: DatasetController = Depends(get_dataset_controller)) -> Response:
    try:
        await controller.delete(dataset_id)
    except DatasetError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(status_code=204)
