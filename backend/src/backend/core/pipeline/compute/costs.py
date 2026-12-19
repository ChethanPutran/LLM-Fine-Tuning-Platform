"""Compute cost per project for one month (d21 "Compute", ISS-0083): GPU-hours times the configured rate.

A step's GPU-hours are its wall-clock time inside the month, counted when

- its type is one that runs a model (``GPU_STEP_TYPES``; collecting, cleaning or deploying is not GPU work), and
- some machine reported a GPU in the utilisation samples taken while it ran (one sample per machine every
  ``SAMPLE_EVERY_SECONDS``, so the window is widened by one interval on each side).

A step is counted as one GPU (the trainers use one device). Prices come from the settings catalog
(``COMPUTE_GPU_HOUR_RATE``, ``COMPUTE_CURRENCY``, ``COMPUTE_MONTHLY_BUDGET``); there is no cost table.
"""

from __future__ import annotations

import bisect
import re
from datetime import UTC, datetime, timedelta
from typing import Any

from backend.common.enums import NodeType
from backend.core.pipeline.compute.samples import SAMPLE_EVERY_SECONDS, SampleStore
from backend.core.pipeline.engine.run_store import RunStore
from backend.core.platform.config import settings

MONTH_PATTERN = re.compile(r"^(?P<year>\d{4})-(?P<month>0[1-9]|1[0-2])$")
SECONDS_PER_HOUR = 3600.0
GPU_STEP_TYPES = frozenset(
    t.value
    for t in (
        NodeType.MODEL_TRAINING,
        NodeType.MODEL_FINETUNING,
        NodeType.MODEL_EVALUATION,
        NodeType.OPTIMIZATION,
        NodeType.BATCH_INFERENCE,
        NodeType.MODEL_GRAPH,
    )
)
DECIMALS = 2


class CostMonthError(ValueError):
    """The month is not YYYY-MM."""


def month_range(month: str) -> tuple[datetime, datetime]:
    """[first instant, first instant of the next month) in UTC."""
    found = MONTH_PATTERN.match(month)
    if not found:
        raise CostMonthError(f"month must be YYYY-MM, got {month!r}")
    year, number = int(found["year"]), int(found["month"])
    start = datetime(year, number, 1, tzinfo=UTC)
    end = datetime(year + number // 12, number % 12 + 1, 1, tzinfo=UTC)
    return start, end


def current_month(now: datetime | None = None) -> str:
    return (now or datetime.now(UTC)).strftime("%Y-%m")


def _time(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _had_gpu(gpu_times: list[datetime], start: datetime, end: datetime) -> bool:
    margin = timedelta(seconds=SAMPLE_EVERY_SECONDS)
    index = bisect.bisect_left(gpu_times, start - margin)
    return index < len(gpu_times) and gpu_times[index] <= end + margin


def gpu_hours_by_project(
    runs: list[dict[str, Any]], gpu_times: list[datetime], start: datetime, end: datetime, now: datetime
) -> dict[str, float]:
    """GPU-hours inside [start, end) per project; ``gpu_times`` are sorted GPU sample times."""
    hours: dict[str, float] = {}
    for run in runs:
        run_end = _time(run.get("ended_at"))
        for step in run.get("steps") or []:
            if str(step.get("type")) not in GPU_STEP_TYPES:
                continue
            began = _time(step.get("started_at"))
            if began is None:
                continue
            finished = _time(step.get("ended_at")) or run_end or now
            if not _had_gpu(gpu_times, began, finished):
                continue
            seconds = (min(finished, end, now) - max(began, start)).total_seconds()
            if seconds > 0:
                project = str(run.get("project_id"))
                hours[project] = hours.get(project, 0.0) + seconds / SECONDS_PER_HOUR
    return hours


def _basis(rate: float, currency: str) -> str:
    what = (
        "GPU-hours of model steps (training, fine-tuning, evaluation, optimization, batch inference, graph training) "
        "that ran while a machine reported a GPU, one GPU per step"
    )
    if not rate:
        return f"{what}; no price per GPU-hour is set (COMPUTE_GPU_HOUR_RATE), so amounts are 0."
    return f"{what}, × {rate:g} {currency} per GPU-hour."


async def cost_report(
    month: str, run_store: RunStore, sample_store: SampleStore, project_names: dict[str, str]
) -> dict[str, Any]:
    """The ComputeCostReport shape for ``month`` (YYYY-MM): totals and the projects with GPU use, largest first."""
    start, end = month_range(month)
    margin = timedelta(seconds=SAMPLE_EVERY_SECONDS)
    runs = await run_store.runs_between(start, end)
    gpu_times = await sample_store.gpu_sample_times(start - margin, end + margin)
    hours = gpu_hours_by_project(runs, gpu_times, start, end, datetime.now(UTC))
    rate, currency = settings.COMPUTE_GPU_HOUR_RATE, settings.COMPUTE_CURRENCY
    ranked = sorted(
        hours.items(), key=lambda entry: (-round(entry[1], DECIMALS), project_names.get(entry[0], entry[0]))
    )
    by_project = [
        {
            "project_id": project_id,
            "project_name": project_names.get(project_id, project_id),
            "amount": round(used * rate, DECIMALS),
            "gpu_hours": round(used, DECIMALS),
        }
        for project_id, used in ranked
    ]
    return {
        "month": month,
        "currency": currency,
        "total": round(sum(hours.values()) * rate, DECIMALS),
        "budget": settings.COMPUTE_MONTHLY_BUDGET or None,
        "basis": _basis(rate, currency),
        "by_project": by_project,
    }
