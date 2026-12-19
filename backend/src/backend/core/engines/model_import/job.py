"""The import job: download the weights (when the model has any), create the graph, bind the weights.

It runs as an asyncio task (the download is async, binding runs in a worker thread) and records its state as a job
in the run store, so GET /jobs/{job_id} reports progress and, when done, the graph in ``summary.graph_id``.
"""

from __future__ import annotations

import asyncio
import logging
import shutil
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from backend.core.engines.data_collection.sources import HttpError
from backend.core.engines.model_import.errors import ModelImportError
from backend.core.engines.model_import.hub import ModelFiles
from backend.core.engines.model_import.weights import bind_weights
from backend.core.engines.model_studio.mgir import ModelPackage
from backend.core.engines.model_studio.store import ModelGraphStore

logger = logging.getLogger(__name__)

JOB_TYPE = "model_import"
DOWNLOAD_SHARE = 0.8  # progress spent downloading
SaveJob = Callable[[dict[str, Any]], Awaitable[None]]


def _now() -> str:
    return datetime.now(UTC).isoformat()


class ImportJobs:
    """Starts import jobs and keeps their tasks alive until they finish."""

    def __init__(self, files: ModelFiles, graphs: ModelGraphStore, save_job: SaveJob, temp_root: Path) -> None:
        self.files = files
        self.graphs = graphs
        self.save_job = save_job
        self.temp_root = temp_root
        self._tasks: dict[str, asyncio.Task[None]] = {}

    async def start(
        self,
        project_id: str,
        analysis: dict[str, Any],
        name: str | None,
        target_graph_id: str | None,
        author: dict[str, str],
    ) -> str:
        """Queue the import; returns the job id."""
        job_id = str(uuid.uuid4())
        record: dict[str, Any] = {
            "job_id": job_id,
            "job_type": JOB_TYPE,
            "type": JOB_TYPE,
            "name": f"Import {analysis['model_ref']}",
            "status": "pending",
            "progress": 0.0,
            "created_at": _now(),
            "updated_at": _now(),
            "project_id": project_id,
            "user_id": author.get("id"),
            "summary": {"source": analysis["source"], "model": analysis["model_ref"]},
        }
        await self.save_job(record)
        task = asyncio.create_task(self._run(record, analysis, name, target_graph_id, author))
        self._tasks[job_id] = task
        task.add_done_callback(lambda _: self._tasks.pop(job_id, None))
        return job_id

    async def wait(self, job_id: str) -> None:
        """Tests: wait for a job's task."""
        task = self._tasks.get(job_id)
        if task is not None:
            await task

    async def _update(self, record: dict[str, Any], **changes: Any) -> None:
        record.update(changes, updated_at=_now())
        await self.save_job(record)

    async def _run(
        self,
        record: dict[str, Any],
        analysis: dict[str, Any],
        name: str | None,
        target_graph_id: str | None,
        author: dict[str, str],
    ) -> None:
        folder = self.temp_root / record["job_id"]
        result = analysis["result"]
        try:
            await self._update(record, status="running", started_at=_now(), progress=0.02)
            checkpoint = await self._download(record, result, folder)
            package = ModelPackage.model_validate({**result["package"], "name": name or result["package"]["name"]})
            if target_graph_id:
                saved = await asyncio.to_thread(self.graphs.save, target_graph_id, package, author)
            else:
                saved = await asyncio.to_thread(self.graphs.create, package, record["project_id"], author)
            summary: dict[str, Any] = {
                **record["summary"],
                "graph_id": saved["id"],
                "revision": saved["revision"],
                "weights_total": len(result["bindings"]),
                "weights_bound": 0,
            }
            if checkpoint is not None:
                out = self.graphs.path(saved["id"]) / "imports" / f"{record['job_id']}.safetensors"
                counts = await asyncio.to_thread(
                    bind_weights, checkpoint, result["weights_format"], result["bindings"], out
                )
                summary.update(weights_bound=counts["bound"], weights_file=str(out))
            else:
                summary["note"] = "The model has no downloadable weights; the graph starts untrained"
            await self._update(record, status="completed", progress=1.0, completed_at=_now(), summary=summary)
            logger.info("Import %s created graph %s", record["job_id"], saved["id"])
        except (ModelImportError, ValueError, OSError, RuntimeError) as exc:
            logger.warning("Import %s failed: %s", record["job_id"], exc)
            await self._update(record, status="failed", error=str(exc), completed_at=_now())
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    async def _download(self, record: dict[str, Any], result: dict[str, Any], folder: Path) -> Path | None:
        url = result.get("weights_url")
        if not url:
            return None
        dest = folder / ("weights.safetensors" if result["weights_format"] == "safetensors" else "weights.pt")

        async def progress(done: int, total: int | None) -> None:
            if total:
                await self._update(record, progress=round(0.02 + DOWNLOAD_SHARE * done / total, 3))

        try:
            await self.files.download(url, dest, progress)
        except HttpError as exc:
            raise ModelImportError(f"Could not download the weights ({exc})") from exc
        return dest
