"""Latency histograms with the model server's fixed bounds, percentiles from them, and the population stability index."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping

from backend.core.engines.ml.serving.metrics import LATENCY_BUCKETS_MS

BOUNDS: tuple[float, ...] = LATENCY_BUCKETS_MS
SLOTS = len(BOUNDS) + 1  # the last slot holds everything slower than the last bound
PSI_FLOOR = 1e-4  # share given to a class one side never saw, so the log stays finite


def empty() -> list[int]:
    """A histogram with no requests."""
    return [0] * SLOTS


def merge(histograms: Iterable[list[int]]) -> list[int]:
    """Slot-wise sum; a histogram of another length (older bounds) is skipped."""
    total = empty()
    for hist in histograms:
        if len(hist) != SLOTS:
            continue
        for i, count in enumerate(hist):
            total[i] += int(count)
    return total


def percentile(hist: list[int], q: float) -> float | None:
    """The ``q`` quantile (0..1) in ms, interpolated linearly inside its slot; None for an empty histogram.

    The overflow slot reports the last bound (a lower limit of the true value)."""
    count = sum(hist)
    if count == 0:
        return None
    rank = q * count
    seen = 0
    for i, n in enumerate(hist):
        if n and seen + n >= rank:
            if i >= len(BOUNDS):
                return float(BOUNDS[-1])
            low = BOUNDS[i - 1] if i else 0.0
            return round(low + (BOUNDS[i] - low) * max(0.0, rank - seen) / n, 1)
        seen += n
    return float(BOUNDS[-1])


def shares(counts: Mapping[str, float]) -> dict[str, float]:
    """Counts as shares that sum to 1 (empty when there are none)."""
    total = float(sum(counts.values()))
    return {k: v / total for k, v in counts.items()} if total > 0 else {}


def psi(reference: Mapping[str, float], current: Mapping[str, float]) -> float:
    """Population stability index of two categorical distributions (counts or shares): sum((c - r) * ln(c / r))."""
    ref, cur = shares(reference), shares(current)
    score = 0.0
    for key in set(ref) | set(cur):
        r = max(ref.get(key, 0.0), PSI_FLOOR)
        c = max(cur.get(key, 0.0), PSI_FLOOR)
        score += (c - r) * math.log(c / r)
    return round(score, 4)
