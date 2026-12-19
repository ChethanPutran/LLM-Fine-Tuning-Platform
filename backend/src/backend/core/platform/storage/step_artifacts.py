"""Move step inputs and outputs through the artifact store around each handler (d16 §8 step 3).

``with_artifacts`` wraps a stage handler's ``execute`` wherever it runs (the API process or a shared-memory worker):

* before: an input the artifact resolver wired from an upstream step (``job.metadata["input_artifacts"]``,
  field path to URI) whose local path does not exist here is downloaded and the field points at the copy;
* after: each output path the step produced is uploaded under ``runs/<execution>/<node>/<output>`` and the result
  gets ``artifacts`` (output key to URI), which later steps and the run history use.

With the local store this is a no-op.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from backend.core.platform.storage.artifact_store import ArtifactStore, LocalArtifactStore, get_artifact_store

logger = logging.getLogger(__name__)

# Result keys that name files a step wrote (endpoint and routes are not files).
FILE_OUTPUTS = ("output_path", "model_path", "report_path", "checkpoint")


def _get(job: Any, path: str) -> Any:
    obj = job
    for part in path.split("."):
        obj = obj.get(part) if isinstance(obj, dict) else getattr(obj, part, None)
    return obj


def _set(job: Any, path: str, value: str) -> None:
    *parents, last = path.split(".")
    obj = job
    for part in parents:
        obj = obj.get(part) if isinstance(obj, dict) else getattr(obj, part)
    if isinstance(obj, dict):
        obj[last] = value
    else:
        setattr(obj, last, value)


def materialize_inputs(job: Any, store: ArtifactStore) -> dict[str, str]:
    """Download inputs that are not on this machine; returns {field: local path} for the ones replaced."""
    replaced: dict[str, str] = {}
    for path, uri in (getattr(job, "metadata", None) or {}).get("input_artifacts", {}).items():
        current = _get(job, path)
        if current and Path(str(current)).exists():
            continue
        local = str(store.open_local(uri))
        _set(job, path, local)
        replaced[path] = local
    if replaced:
        logger.info("Downloaded step inputs: %s", replaced)
    return replaced


def upload_outputs(job: Any, result: dict[str, Any], store: ArtifactStore) -> dict[str, str]:
    """Upload the files a step produced; returns {output key: URI}."""
    meta = getattr(job, "metadata", None) or {}
    execution = str(meta.get("execution_id") or getattr(job, "execution_id", None) or "adhoc")
    node = str(meta.get("node_id") or getattr(job, "node_id", None) or getattr(job, "job_id", "step"))
    uploaded: dict[str, str] = {}
    for key in FILE_OUTPUTS:
        value = result.get(key)
        if isinstance(value, str) and value and Path(value).exists():
            uploaded[key] = store.put(Path(value), f"runs/{execution}/{node}/{key}")
    return uploaded


def with_artifacts(execute: Callable[[Any], Awaitable[Any]]) -> Callable[[Any], Awaitable[Any]]:
    async def run(job: Any) -> Any:
        store = get_artifact_store()
        if isinstance(store, LocalArtifactStore):
            return await execute(job)
        await asyncio.to_thread(materialize_inputs, job, store)
        result = await execute(job)
        if isinstance(result, dict):
            artifacts = await asyncio.to_thread(upload_outputs, job, result, store)
            if artifacts:
                result["artifacts"] = artifacts
        return result

    run.__name__ = getattr(execute, "__name__", "execute")
    return run
