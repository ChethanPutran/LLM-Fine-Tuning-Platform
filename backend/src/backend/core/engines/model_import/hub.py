"""Files from the Hugging Face Hub (and other model hosts) over the polite HTTP client (ISS-0023 rules: public
addresses only, timeouts, a rate limit). Tests pass a fake client with the same two methods; they never touch the
network."""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any, Protocol

from backend.core.engines.data_collection.sources import HttpError, PoliteHttpClient
from backend.core.engines.model_import.config import MODEL_IMPORT
from backend.core.engines.model_import.errors import ModelImportError

logger = logging.getLogger(__name__)

HUB = "https://huggingface.co"
MODEL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}(/[A-Za-z0-9][A-Za-z0-9._-]{0,95})?$")
NOT_FOUND = 404

Progress = Callable[[int, int | None], Awaitable[None]]


class ModelFiles(Protocol):
    """Reads a model's small files and downloads its weights."""

    async def fetch_json(self, url: str) -> dict[str, Any]: ...

    async def download(self, url: str, dest: Path, on_progress: Progress) -> None: ...


def check_model_id(model_id: str) -> str:
    """A Hub model id (``org/name`` or ``name``); raises ModelImportError for anything else."""
    model_id = model_id.strip()
    if not MODEL_ID.match(model_id) or ".." in model_id:
        raise ModelImportError(f"{model_id!r} is not a Hugging Face model id (org/name)")
    return model_id


def file_url(model_id: str, filename: str) -> str:
    """The download URL of a file in a Hub model repository (main branch)."""
    return f"{HUB}/{check_model_id(model_id)}/resolve/main/{filename}"


class PoliteModelFiles:
    """``ModelFiles`` over ``PoliteHttpClient``."""

    async def fetch_json(self, url: str) -> dict[str, Any]:
        async with PoliteHttpClient(
            timeout=MODEL_IMPORT.http_timeout_seconds,
            requests_per_second=MODEL_IMPORT.requests_per_second,
            max_concurrency=1,
        ) as client:
            try:
                text, _ = await client.request(url, max_bytes=MODEL_IMPORT.max_config_bytes)
            except HttpError as exc:
                if exc.status == NOT_FOUND:
                    raise ModelImportError(f"Not found on the Hub: {url}") from exc
                raise ModelImportError(f"The Hub answered HTTP {exc.status} for {url}") from exc
        try:
            data = json.loads(text)
        except ValueError as exc:
            raise ModelImportError(f"{url} is not valid JSON") from exc
        if not isinstance(data, dict):
            raise ModelImportError(f"{url} is not a JSON object")
        return data

    async def download(self, url: str, dest: Path, on_progress: Progress) -> None:
        async def guarded(done: int, total: int | None) -> None:
            if max(done, total or 0) > MODEL_IMPORT.max_weights_bytes:
                raise ModelImportError(
                    f"The weights are larger than the {MODEL_IMPORT.max_weights_bytes // 2**20} MB import limit"
                )
            await on_progress(done, total)

        async with PoliteHttpClient(
            timeout=MODEL_IMPORT.download_timeout_seconds,
            requests_per_second=MODEL_IMPORT.requests_per_second,
            max_concurrency=1,
        ) as client:
            await client.download(url, dest, guarded, timeout=MODEL_IMPORT.download_timeout_seconds)
        logger.info("Downloaded %s (%d bytes)", url, dest.stat().st_size)
