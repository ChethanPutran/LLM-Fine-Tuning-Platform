"""Domain types of sweeps: states, strategies, a search-space parameter, and the errors the service raises."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class SweepStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    STOPPED = "stopped"
    FAILED = "failed"


class TrialStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    PRUNED = "pruned"
    STOPPED = "stopped"
    FAILED = "failed"


class Strategy(StrEnum):
    GRID = "grid"
    RANDOM = "random"
    BAYESIAN = "bayesian"


class ParameterKind(StrEnum):
    CHOICE = "choice"
    UNIFORM = "uniform"
    LOG_UNIFORM = "log_uniform"
    INT_UNIFORM = "int_uniform"


TERMINAL_SWEEP = {SweepStatus.COMPLETED, SweepStatus.STOPPED, SweepStatus.FAILED}
LIVE_TRIAL = {TrialStatus.QUEUED, TrialStatus.RUNNING}
FINISHED_TRIAL = {TrialStatus.COMPLETED, TrialStatus.PRUNED, TrialStatus.STOPPED, TrialStatus.FAILED}


@dataclass(frozen=True)
class Parameter:
    """One searched training setting: a list of ``values`` (choice) or a ``low``..``high`` range."""

    key: str
    kind: ParameterKind
    low: float | None = None
    high: float | None = None
    values: tuple[Any, ...] = ()

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Parameter:
        values = raw.get("values")
        return cls(
            key=str(raw["key"]),
            kind=ParameterKind(raw["kind"]),
            low=None if raw.get("low") is None else float(raw["low"]),
            high=None if raw.get("high") is None else float(raw["high"]),
            values=tuple(values) if values else (),
        )


class SweepError(ValueError):
    """A sweep request with invalid values; the message says what to change (400)."""


class SweepNotFoundError(LookupError):
    """No sweep with that id in the project (404)."""


class SweepStateError(RuntimeError):
    """The action does not apply to the sweep in its current state (409)."""
