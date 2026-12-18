"""Models of the run log endpoints behind the Logs screen (d21 "Logs"): structured lines, search and per-step counts."""

from __future__ import annotations

from typing import Any, ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field

LogLevel = Literal["debug", "info", "warning", "error"]


class _Example(BaseModel):
    EXAMPLE: ClassVar[dict[str, Any]] = {}

    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        if cls.EXAMPLE:
            cls.model_config = ConfigDict(json_schema_extra={"examples": [cls.EXAMPLE]})


class LogEntry(_Example):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "line": 4304,
        "timestamp": "2026-12-18T11:30:47.233000+00:00",
        "level": "info",
        "node_id": "train",
        "message": "epoch 13/20 done train_loss 0.4731 val_loss 0.5049 val_acc 0.901 (12.1 s)",
    }
    line: int = Field(description="Stable line number within the run (increasing, not contiguous)")
    timestamp: str = Field(description="ISO 8601")
    level: LogLevel
    node_id: str | None = Field(None, description="The step, or null for run-level lines")
    message: str


class LogEntryPage(_Example):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "items": [LogEntry.EXAMPLE],
        "next_cursor": None,
        "prev_cursor": "b4304",
        "total": 4318,
    }
    items: list[LogEntry]
    next_cursor: str | None = Field(None, description="Pass as cursor for the lines after this page; null at the end")
    prev_cursor: str | None = Field(None, description="Pass as cursor for the lines before this page")
    total: int = Field(description="Lines matching node_id and levels")


class LogSearchResult(_Example):
    EXAMPLE: ClassVar[dict[str, Any]] = {"q": "val_acc", "lines": [4297, 4303, 4304], "truncated": False}
    q: str
    lines: list[int] = Field(description="Matching line numbers in order")
    truncated: bool = Field(description="True when only the first 1000 matches are listed")


class StepLogSummary(_Example):
    EXAMPLE: ClassVar[dict[str, Any]] = {"node_id": "train", "lines": 2100, "warnings": 1, "errors": 0}
    node_id: str | None = Field(None, description="null for run-level lines")
    lines: int
    warnings: int
    errors: int
