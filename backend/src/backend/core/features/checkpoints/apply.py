"""Applying a retention policy to one training step's output folder (called by the training handler).

The checkpoints on disk and their metrics come from ``run_insights.scan_checkpoints`` (the same view the Checkpoints
screen lists), so the screen and the pruning agree on ids, steps and metric values.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.core.engines.ml.training.retention import RetentionPolicy, prune
from backend.core.pipeline.engine.metric_series import METRIC_SERIES_KEY
from backend.core.pipeline.engine.run_insights import scan_checkpoints


def apply_retention(
    output_dir: Path, metric_series: list[dict[str, Any]], policy: RetentionPolicy, keep_newest: bool
) -> list[dict[str, Any]]:
    """Prune the step's checkpoints the policy does not keep; ``keep_newest`` while the step is still training."""
    step = {"outputs": {"output_path": str(output_dir)}, METRIC_SERIES_KEY: list(metric_series)}
    return prune(output_dir, scan_checkpoints(step), policy, keep_newest)
