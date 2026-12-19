"""Background jobs that are not pipeline steps: a Hub import, saving labels as a dataset version, scoring items.

A job runs as an asyncio task in the API process (blocking parts go to a worker thread), reports its progress, and
is recorded in the run store's ``jobs`` table through a sink, so ``GET /jobs`` and ``GET /jobs/{job_id}`` show it like
any job. Job ids are UUIDs, as the jobs routes expect. These jobs are not scheduled by the orchestrator: they cannot be
paused or stopped from the Jobs screen (ISS-0151); a server shutdown stops them at their next progress report.
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger(__name__)

JobSink = Callable[[dict[str, Any]], Awaitable[None]]
SAVE_INTERVAL_S = 1.0


class JobStopped(RuntimeError):
    """The job was stopped (server shutdown) before it finished."""


def new_job_id() -> str:
    """A job id (a UUID, as the jobs routes expect); pass it to ``start`` to record it elsewhere first."""
    return str(uuid.uuid4())


def _now() -> str:
    return datetime.now(UTC).isoformat()


class Progress:
    """Handed to a job's work: ``update`` may be called from the event loop or from a worker thread."""

    def __init__(self, jobs: BackgroundJobs, record: dict[str, Any], loop: asyncio.AbstractEventLoop) -> None:
        self._jobs = jobs
        self._record = record
        self._loop = loop
        self._stop = threading.Event()
        self._last_save = 0.0

    @property
    def job_id(self) -> str:
        return str(self._record["job_id"])

    def stopped(self) -> bool:
        return self._stop.is_set()

    def stop(self) -> None:
        self._stop.set()

    def update(self, progress: float, message: str) -> None:
        """Record progress (0–100) and a status line; raises JobStopped once the job is stopped."""
        if self._stop.is_set():
            raise JobStopped(f"Job {self.job_id} was stopped")
        self._record.update(progress=round(max(0.0, min(100.0, progress)), 1), summary=message, updated_at=_now())
        if time.monotonic() - self._last_save >= SAVE_INTERVAL_S:
            self._last_save = time.monotonic()
            snapshot = dict(self._record)
            if self._on_loop():
                self._jobs.save_soon(snapshot)
            else:
                self._loop.call_soon_threadsafe(self._jobs.save_soon, snapshot)

    def _on_loop(self) -> bool:
        try:
            return asyncio.get_running_loop() is self._loop
        except RuntimeError:
            return False


class BackgroundJobs:
    """Starts jobs and keeps their records; one instance per process (``dependencies.data``)."""

    def __init__(self, sink: JobSink | None = None) -> None:
        self._sink = sink
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._progress: dict[str, Progress] = {}
        self._pending_saves: set[asyncio.Task[None]] = set()

    def save_soon(self, record: dict[str, Any]) -> None:
        if self._sink is None:
            return
        task = asyncio.get_running_loop().create_task(self._save(record))
        self._pending_saves.add(task)
        task.add_done_callback(self._pending_saves.discard)

    async def _save(self, record: dict[str, Any]) -> None:
        if self._sink is not None:
            try:
                await self._sink(record)
            except Exception:
                logger.exception("Could not record job %s", record.get("job_id"))

    async def start(
        self,
        job_type: str,
        name: str,
        project_id: str,
        user_id: str | None,
        work: Callable[[Progress], Awaitable[dict[str, Any]]],
        on_end: Callable[[str, dict[str, Any] | None, str | None], Awaitable[None]] | None = None,
        job_id: str | None = None,
    ) -> str:
        """Start ``work`` and return the job id. ``on_end(status, result, error)`` runs when it ends."""
        job_id = job_id or new_job_id()
        now = _now()
        record: dict[str, Any] = {
            "job_id": job_id,
            "job_type": job_type,
            "type": job_type,
            "name": name,
            "status": "running",
            "progress": 0.0,
            "created_at": now,
            "started_at": now,
            "updated_at": now,
            "user_id": user_id,
            "project_id": project_id,
            "summary": "Starting",
        }
        progress = Progress(self, record, asyncio.get_running_loop())
        await self._save(dict(record))
        task = asyncio.create_task(self._run(record, progress, work, on_end), name=f"job-{job_type}-{job_id}")
        self._tasks[job_id] = task
        self._progress[job_id] = progress
        task.add_done_callback(lambda _: (self._tasks.pop(job_id, None), self._progress.pop(job_id, None)))
        return job_id

    async def _run(
        self,
        record: dict[str, Any],
        progress: Progress,
        work: Callable[[Progress], Awaitable[dict[str, Any]]],
        on_end: Callable[[str, dict[str, Any] | None, str | None], Awaitable[None]] | None,
    ) -> None:
        result: dict[str, Any] | None = None
        error: str | None = None
        try:
            result = await work(progress)
            record.update(status="completed", progress=100.0, summary=str(result.get("summary") or "Done"))
            record["metrics"] = {k: v for k, v in result.items() if isinstance(v, int | float | str) and k != "summary"}
        except JobStopped as exc:
            error = str(exc)
            record.update(status="cancelled", error=error)
        except Exception as exc:
            error = str(exc) or type(exc).__name__
            logger.exception("Job %s (%s) failed", record["job_id"], record["job_type"])
            record.update(status="failed", error=error)
        record.update(completed_at=_now(), updated_at=_now())
        await self._save(dict(record))
        if on_end is not None:
            try:
                await on_end(str(record["status"]), result, error)
            except Exception:
                logger.exception("The end handler of job %s failed", record["job_id"])

    def running(self) -> set[str]:
        return set(self._tasks)

    async def wait(self, job_id: str) -> None:
        """Wait for a job of this process to end (tests)."""
        task = self._tasks.get(job_id)
        if task is not None:
            await asyncio.wait({task})
        if self._pending_saves:
            await asyncio.wait(set(self._pending_saves))

    async def shutdown(self) -> None:
        """Stop every job at its next progress report and wait for them."""
        for progress in self._progress.values():
            progress.stop()
        tasks = list(self._tasks.values())
        if tasks:
            await asyncio.wait(tasks, timeout=10)
