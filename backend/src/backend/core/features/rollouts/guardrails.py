"""Guardrail checks of a rollout's candidate, from its own metric buckets (the version's rows only).

- ``error_rate`` and ``latency_p95_ms`` are measured; with fewer requests than ``min_samples`` (default
  ``DEFAULT_MIN_REQUESTS``) the guardrail is ``watching``.
- ``accuracy_on_feedback`` needs labelled feedback on served predictions, which the platform does not collect, so it
  is always ``watching`` and never gates a stage or triggers a rollback (ISS-0168).
"""

from __future__ import annotations

from typing import Any

from backend.core.features.monitoring import traffic
from backend.core.features.rollouts.plans import GUARDRAIL_LABELS

DEFAULT_MIN_REQUESTS = 20
MEASURED = ("error_rate", "latency_p95_ms")


def _format(metric: str, value: float) -> str:
    return f"{value * 100:.1f}%" if metric == "error_rate" else f"{value:.0f} ms"


def check(guardrail: dict[str, Any], buckets: list[dict[str, Any]], candidate_version: int) -> dict[str, Any]:
    """The Guardrail view of one guardrail over the candidate's buckets."""
    metric, limit = guardrail["metric"], float(guardrail["limit"])
    view = {
        "metric": metric,
        "label": GUARDRAIL_LABELS[metric],
        "limit": limit,
        "min_samples": guardrail.get("min_samples"),
        "candidate_value": None,
    }
    if metric not in MEASURED:
        return {
            **view,
            "status": "watching",
            "detail": "Labelled feedback on served predictions is not collected yet",
        }
    needed = int(guardrail.get("min_samples") or DEFAULT_MIN_REQUESTS)
    totals = traffic(buckets)
    if totals["requests"] < needed:
        return {
            **view,
            "status": "watching",
            "detail": f"{totals['requests']} requests to v{candidate_version} so far; needs {needed}",
        }
    value = totals["error_rate"] if metric == "error_rate" else totals["latency_p95_ms"]
    if value is None:
        return {**view, "status": "watching", "detail": "no latency recorded yet"}
    failing = value > limit
    return {
        **view,
        "candidate_value": round(float(value), 4),
        "status": "failing" if failing else "passing",
        "detail": f"v{candidate_version} {_format(metric, value)} vs limit {_format(metric, limit)}",
    }
