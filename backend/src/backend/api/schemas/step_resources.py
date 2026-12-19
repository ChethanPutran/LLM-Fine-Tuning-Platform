"""Response model of a step's resource samples (d21 "FailedRun": GPU memory, utilisation, CPU and RAM over time)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, ClassVar

from pydantic import Field

from backend.api.schemas.base import Contract


def _gpu_sample(step: int, gb: float) -> dict[str, Any]:
    """One GPU memory sample of the failed training step (about 7 steps a second)."""
    t = datetime(2026, 12, 13, 21, 4, 10) + timedelta(seconds=round(step * 0.14))
    return {
        "t": t.isoformat() + "Z",
        "step": step,
        "gpu_memory_gb": gb,
        "gpu_util": 97.0,
        "cpu_percent": 38.0,
        "ram_gb": 21.0,
    }


class StepResourceUsage(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "node_id": "train",
        "samples": [
            _gpu_sample(0, 1.2),
            _gpu_sample(20, 6.1),
            _gpu_sample(120, 9.8),
            _gpu_sample(300, 12.4),
            _gpu_sample(450, 14.9),
            _gpu_sample(470, 13.2),
            _gpu_sample(650, 16.8),
            _gpu_sample(880, 19.4),
            _gpu_sample(920, 17.6),
            _gpu_sample(1100, 21.3),
            _gpu_sample(1250, 23.2),
            _gpu_sample(1312, 24.0),
        ],
        "limits": {"gpu_memory_gb": 24.0, "ram_gb": 64.0},
        "markers": [
            {"step": 0, "label": "start"},
            {"step": 450, "label": "epoch 1"},
            {"step": 900, "label": "epoch 2"},
            {"step": 1312, "label": "step 412"},
        ],
        "steps_total": 1350,
    }
    node_id: str
    samples: list[StepResourceUsageSamplesItem]
    limits: StepResourceUsageLimits
    markers: list[StepResourceUsageMarkersItem] = Field(description="e.g. epoch boundaries, failure point")
    steps_total: int | None = Field(None, description="steps the step was set to run (the chart's x axis end)")


class StepResourceUsageLimits(Contract):
    gpu_memory_gb: float | None = Field(None)
    ram_gb: float | None = Field(None)


class StepResourceUsageMarkersItem(Contract):
    step: int
    label: str


class StepResourceUsageSamplesItem(Contract):
    t: datetime
    step: int | None = Field(None)
    gpu_memory_gb: float | None = Field(None)
    gpu_util: float | None = Field(None)
    cpu_percent: float | None = Field(None)
    ram_gb: float | None = Field(None)


StepResourceUsage.model_rebuild()
