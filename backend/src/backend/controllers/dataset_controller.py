"""Uploaded datasets: stream an upload to disk, list, describe and delete (core/datasets/store.py)."""

from __future__ import annotations

import logging
from typing import Any, Protocol

from starlette.concurrency import run_in_threadpool

from backend.core.config import settings
from backend.core.datasets.store import DatasetError, DatasetStore
from backend.core.pipeline_engine.artifact_files import describe
from backend.core.projects import DEFAULT_PROJECT, project_of

logger = logging.getLogger(__name__)

CHUNK_BYTES = 1 << 20


class AsyncReadable(Protocol):
    filename: str | None

    async def read(self, size: int = -1) -> bytes: ...


class DatasetController:
    def __init__(self, store: DatasetStore | None = None) -> None:
        self.store = store or DatasetStore(settings.DATA_STORAGE_PATH / "uploads", settings.MAX_UPLOAD_MB * 2**20)

    async def upload(self, file: AsyncReadable, project_id: str = DEFAULT_PROJECT) -> dict[str, Any]:
        """Stream ``file`` into the store in 1 MB chunks; disk writes and unzipping run off the event loop."""
        writer = await run_in_threadpool(self.store.writer, file.filename or "", project_id)
        try:
            while chunk := await file.read(CHUNK_BYTES):
                await run_in_threadpool(writer.write, chunk)
        except BaseException:
            writer.abort()
            raise
        meta = await run_in_threadpool(writer.finish)
        logger.info("Stored dataset %s (%s, %d bytes)", meta["id"], meta["kind"], meta["size_bytes"])
        return meta

    async def list(self, project_id: str | None = None) -> list[dict[str, Any]]:
        return await run_in_threadpool(self.store.list, project_id)

    async def _get(self, dataset_id: str, project_id: str | None) -> dict[str, Any]:
        """The dataset's metadata; with ``project_id``, one of another project is reported as unknown (ISS-0045)."""
        meta = await run_in_threadpool(self.store.get, dataset_id)
        if project_id is not None and project_of(meta) != project_id:
            raise DatasetError(f"Unknown dataset {dataset_id!r}")
        return meta

    async def details(self, dataset_id: str, project_id: str | None = None) -> dict[str, Any]:
        """The dataset's metadata with its file list and the first records of a text file (as for run artifacts)."""
        meta = await self._get(dataset_id, project_id)
        return {**meta, **await run_in_threadpool(describe, meta["path"])}

    async def delete(self, dataset_id: str, project_id: str | None = None) -> None:
        """Delete a dataset; with ``project_id``, one of another project is reported as unknown (ISS-0045)."""
        await self._get(dataset_id, project_id)
        await run_in_threadpool(self.store.delete, dataset_id)
