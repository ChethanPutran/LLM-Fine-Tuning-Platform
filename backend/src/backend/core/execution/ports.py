"""What the execution workers need from whatever runs pipelines, so `execution` does not import the engine."""

from __future__ import annotations

from typing import Any, Protocol

from backend.common.enums import ExecutionEvent


class EventEmitter(Protocol):
    """The pipeline executor, as the workers see it: they report a job's end through its event bus."""

    async def _emit_event(self, event: ExecutionEvent, data: dict[str, Any]) -> None: ...

    async def _get_event_type(
        self, job_type: str, action: str = "complete", failed: bool = False
    ) -> ExecutionEvent: ...
