"""How a trainer reports progress and sees pause/stop without importing the pipeline engine."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


class TrainingStopped(Exception):
    """Raised when the user stops a run before any checkpoint was useful."""


@dataclass
class RunHooks:
    """Callbacks from the training loop (all optional, called from the training thread)."""

    report: Callable[[float | None, str, dict[str, Any]], None] = lambda p, m, metrics: None  # None = keep progress
    control: Callable[[], str | None] = lambda: None  # "paused" | "stopped" | None
    checkpoint_saved: Callable[[], None] = lambda: None  # after each checkpoint is written (retention pruning)
