"""Prediction drift: the population stability index (PSI) of the predicted-class shares against a reference.

The reference is the class distribution (per-class ``support``) of the newest evaluation report of the deployed model,
that is the labelled data the model was checked on. Without such a report there is no reference and nothing is
measured; the Monitoring screen says so. Numeric input features are not measured: the model servers do not record
input statistics, and no reference distribution of the inputs is stored (ISS-0167).
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Literal

from backend.core.features.evaluation.reports import EvaluationReports
from backend.core.features.monitoring import histogram
from backend.core.features.monitoring.store import MonitoringStore

logger = logging.getLogger(__name__)

DRIFT_INPUT = "predicted class"
DRIFT_MEASURE = "psi"
WINDOW_MINUTES = 60  # predictions compared with the reference
EVERY_MINUTES = 10  # how often a deployment's drift is measured
MIN_PREDICTIONS = 50  # fewer predictions in the window give too noisy a PSI
PSI_WARNING = 0.1  # the usual reading: < 0.1 stable, 0.1-0.25 moderate shift, > 0.25 significant shift
PSI_CRITICAL = 0.25

Status = Literal["good", "warning", "critical"]


def status_of(score: float) -> Status:
    """good / warning / critical for a PSI value."""
    if score >= PSI_CRITICAL:
        return "critical"
    if score >= PSI_WARNING:
        return "warning"
    return "good"


async def reference(reports: EvaluationReports, project_id: str, model_uri: str) -> dict[str, Any] | None:
    """``{"report_id", "counts"}`` from the newest evaluation report of the model with per-class support, or None."""
    if not model_uri:
        return None
    found = await reports.latest_for_model(project_id, model_uri)
    if found is None:
        return None
    summary, report = found
    counts = {
        str(name): float(row.get("support") or 0)
        for name, row in (report.get("per_class") or {}).items()
        if isinstance(row, dict)
    }
    if not sum(counts.values()):
        return None
    return {"report_id": summary["report_id"], "counts": counts}


def class_counts(buckets: list[dict[str, Any]]) -> dict[str, int]:
    """Predicted-class counts summed over buckets."""
    total: dict[str, int] = {}
    for bucket in buckets:
        for label, n in (bucket.get("class_counts") or {}).items():
            total[label] = total.get(label, 0) + int(n)
    return total


async def measure(
    store: MonitoringStore, deployment_id: str, ref: dict[str, Any], now: datetime
) -> dict[str, Any] | None:
    """Score the last hour's predictions against ``ref`` and store the result; None when too few predictions."""
    counts = class_counts(await store.buckets(deployment_id, now - timedelta(minutes=WINDOW_MINUTES)))
    if sum(counts.values()) < MIN_PREDICTIONS:
        return None
    score = histogram.psi(ref["counts"], counts)
    status = status_of(score)
    await store.add_drift(deployment_id, DRIFT_INPUT, DRIFT_MEASURE, score, status, now)
    return {"input": DRIFT_INPUT, "measure": DRIFT_MEASURE, "score": score, "status": status, "at": now}
