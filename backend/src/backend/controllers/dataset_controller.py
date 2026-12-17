"""Uploaded datasets: stream an upload to disk, list and delete (core/datasets/store.py)."""

from __future__ import annotations

import logging
from typing import Any, Protocol

from starlette.concurrency import run_in_threadpool

from backend.core.config import settings
from backend.core.datasets.store import DatasetStore

logger = logging.getLogger(__name__)

CHUNK_BYTES = 1 << 20


class AsyncReadable(Protocol):
    filename: str | None

    async def read(self, size: int = -1) -> bytes: ...


class DatasetController:
    def __init__(self, store: DatasetStore | None = None) -> None:
        self.store = store or DatasetStore(settings.DATA_STORAGE_PATH / "uploads", settings.MAX_UPLOAD_MB * 2**20)

    async def upload(self, file: AsyncReadable) -> dict[str, Any]:
        """Stream ``file`` into the store in 1 MB chunks; disk writes and unzipping run off the event loop."""
        writer = await run_in_threadpool(self.store.writer, file.filename or "")
        try:
            while chunk := await file.read(CHUNK_BYTES):
                await run_in_threadpool(writer.write, chunk)
        except BaseException:
            writer.abort()
            raise
        meta = await run_in_threadpool(writer.finish)
        logger.info("Stored dataset %s (%s, %d bytes)", meta["id"], meta["kind"], meta["size_bytes"])
        return meta

    async def list(self) -> list[dict[str, Any]]:
        return await run_in_threadpool(self.store.list)

    async def delete(self, dataset_id: str) -> None:
        await run_in_threadpool(self.store.delete, dataset_id)
