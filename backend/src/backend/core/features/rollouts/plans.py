"""Rollout plans: default stages per strategy, default guardrails, and validation of a requested plan."""

from __future__ import annotations

from typing import Any

STRATEGIES = ("canary", "ab", "blue_green")
# (candidate percent, soak minutes) per stage; the last stage sends all traffic to the candidate.
DEFAULT_STAGES: dict[str, list[tuple[int, int]]] = {
    "canary": [(10, 120), (25, 120), (50, 240), (100, 0)],
    "ab": [(50, 1440), (100, 0)],  # an even split for a day, then the candidate
    "blue_green": [(100, 0)],  # switch at once; guardrails can still roll it back
}
GUARDRAIL_LABELS = {
    "error_rate": "Error rate",
    "latency_p95_ms": "Latency p95",
    "accuracy_on_feedback": "Accuracy on labelled feedback",
}
DEFAULT_GUARDRAILS: list[dict[str, Any]] = [
    {"metric": "error_rate", "limit": 0.01, "min_samples": None},
    {"metric": "latency_p95_ms", "limit": 200.0, "min_samples": None},
]
DEFAULT_ROLLBACK_AFTER_MINUTES = 10
DEFAULT_KEEP_BASELINE_DAYS = 7
MAX_STAGES = 10
FULL_TRAFFIC = 100  # percent


class RolloutPlanError(ValueError):
    """A requested plan that cannot run, explained."""


def stages_for(strategy: str, requested: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """The validated stages: the requested ones or the strategy's defaults."""
    if strategy not in STRATEGIES:
        raise RolloutPlanError(f"Unknown strategy {strategy!r}; use one of {', '.join(STRATEGIES)}")
    stages = requested or [{"percent": p, "soak_minutes": m} for p, m in DEFAULT_STAGES[strategy]]
    if len(stages) > MAX_STAGES:
        raise RolloutPlanError(f"A rollout has at most {MAX_STAGES} stages")
    previous = 0
    for stage in stages:
        percent, soak = int(stage["percent"]), int(stage["soak_minutes"])
        if not 1 <= percent <= FULL_TRAFFIC or percent <= previous:
            raise RolloutPlanError("Stage percentages must rise from 1 to 100")
        if soak < 0:
            raise RolloutPlanError("Soak times cannot be negative")
        previous = percent
    if previous != FULL_TRAFFIC:
        raise RolloutPlanError("The last stage must send 100% of the traffic to the candidate")
    return [{"percent": int(s["percent"]), "soak_minutes": int(s["soak_minutes"])} for s in stages]


def guardrails_for(requested: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """The validated guardrails: the requested ones or the defaults."""
    guardrails = DEFAULT_GUARDRAILS if requested is None else requested
    out = []
    for guardrail in guardrails:
        metric = guardrail["metric"]
        if metric not in GUARDRAIL_LABELS:
            raise RolloutPlanError(f"Unknown guardrail {metric!r}; use one of {', '.join(GUARDRAIL_LABELS)}")
        limit = float(guardrail["limit"])
        samples = guardrail.get("min_samples")
        if limit < 0 or (samples is not None and int(samples) < 1):
            raise RolloutPlanError("Guardrail limits cannot be negative and min_samples must be at least 1")
        out.append({"metric": metric, "limit": limit, "min_samples": int(samples) if samples is not None else None})
    return out


def keep_note(baseline_version: int, keep_days: int | None) -> str | None:
    """The final stage's note about the baseline."""
    if not keep_days:
        return None
    return f"v{baseline_version} kept {keep_days} days"
