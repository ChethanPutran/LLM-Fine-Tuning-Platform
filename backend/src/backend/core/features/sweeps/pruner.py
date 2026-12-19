"""Reading a trial's progress from its training step's chart points, and the median pruner.

A trial's intermediate values are the objective metric per epoch: the last value charted while the epoch ran (a
point with ``epoch`` e > k-1 and <= k counts for epoch k; the graph trainer charts whole epochs, the LM trainer
fractions). The median pruner stops a running trial at epoch k (k >= ``warmup_epochs``) when its value is worse than
the median of the other trials' values at epoch k, once at least ``MIN_TRIALS_TO_COMPARE`` others reached it.
"""

from __future__ import annotations

import math
import statistics
from typing import Any

MIN_TRIALS_TO_COMPARE = 2
_EPSILON = 1e-9


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def epoch_values(series: list[dict[str, Any]], metric: str) -> dict[int, float]:
    """{epoch: objective value} from a step's chart points (points without an epoch are skipped)."""
    out: dict[int, float] = {}
    for point in series:
        epoch, value = _number(point.get("epoch")), _number(point.get(metric))
        if epoch is None or value is None:
            continue
        out[max(1, math.ceil(epoch - _EPSILON))] = value
    return out


def epochs_completed(series: list[dict[str, Any]]) -> int:
    """Whole epochs the step has finished, from the highest ``epoch`` it charted."""
    epochs = [e for p in series if (e := _number(p.get("epoch"))) is not None]
    return math.floor(max(epochs) + _EPSILON) if epochs else 0


def last_value(series: list[dict[str, Any]], metric: str) -> float | None:
    """The last value of ``metric`` the step charted."""
    for point in reversed(series):
        value = _number(point.get(metric))
        if value is not None:
            return value
    return None


def should_prune(values: dict[int, float], others: list[dict[int, float]], maximize: bool, warmup_epochs: int) -> bool:
    """True when the trial's latest epoch value is worse than the other trials' median at that epoch."""
    if not values:
        return False
    epoch = max(values)
    if epoch < max(1, warmup_epochs):
        return False
    peers = [o[epoch] for o in others if epoch in o]
    if len(peers) < MIN_TRIALS_TO_COMPARE:
        return False
    median = statistics.median(peers)
    return values[epoch] < median if maximize else values[epoch] > median
