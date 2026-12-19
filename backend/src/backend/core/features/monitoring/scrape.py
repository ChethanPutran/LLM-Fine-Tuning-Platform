"""Reading a model server's ``GET /metrics`` and turning its cumulative counters into increments.

The server's counters only grow while its process lives (``core/engines/ml/serving/metrics.py``), so a missed scrape loses
nothing: the next difference contains it. A restart shows as a new ``instance`` (or smaller counts); the new totals are
then the increment. A container first seen long after it started is only remembered, not counted, because its earlier
requests may already be in the buckets (the platform restarted); at most the requests between the platform's last
scrape and its restart are lost.
"""

from __future__ import annotations

import http.client
import json
import logging
import urllib.error
import urllib.request
from typing import Any

from backend.core.engines.ml.serving.metrics import METRICS_PATH

logger = logging.getLogger(__name__)

SCRAPE_TIMEOUT_SECONDS = 5.0
COUNTERS = ("requests", "errors", "forward_errors")


class ScrapeError(RuntimeError):
    """The model server did not answer /metrics usefully (older image, down, wrong key)."""


def fetch_metrics(base_url: str, api_key: str = "") -> dict[str, Any]:
    """The server's cumulative counters (blocking; call it in a thread)."""
    headers = {"X-API-Key": api_key} if api_key else {}
    request = urllib.request.Request(base_url.rstrip("/") + METRICS_PATH, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=SCRAPE_TIMEOUT_SECONDS) as response:
            data = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        raise ScrapeError(f"{base_url}{METRICS_PATH} answered {exc.code}") from exc
    except (OSError, http.client.HTTPException, ValueError) as exc:  # ValueError: not JSON
        raise ScrapeError(f"{base_url}{METRICS_PATH} failed: {exc}") from exc
    if not isinstance(data, dict) or "instance" not in data or "requests" not in data:
        raise ScrapeError(f"{base_url}{METRICS_PATH} is not a model server metrics document")
    return data


def _as_increment(snapshot: dict[str, Any]) -> dict[str, Any]:
    return {
        **{k: int(snapshot.get(k) or 0) for k in COUNTERS},
        "latency_hist": [int(n) for n in snapshot.get("latency_hist") or []],
        "class_counts": {str(k): int(v) for k, v in (snapshot.get("class_counts") or {}).items()},
    }


class CounterTracker:
    """Remembers the last snapshot per container and returns what happened since."""

    def __init__(self, fresh_seconds: float) -> None:
        self.fresh_seconds = fresh_seconds
        self._last: dict[str, dict[str, Any]] = {}

    def increment(self, key: str, snapshot: dict[str, Any], now: float) -> dict[str, Any] | None:
        """The increment since the last snapshot of ``key``; None when there is nothing to count yet."""
        previous = self._last.get(key)
        self._last[key] = snapshot
        if previous is None:
            started = float(snapshot.get("started_at") or 0)
            return _as_increment(snapshot) if now - started <= self.fresh_seconds else None
        restarted = previous.get("instance") != snapshot.get("instance") or int(snapshot.get("requests") or 0) < int(
            previous.get("requests") or 0
        )
        if restarted:
            return _as_increment(snapshot)
        now_inc, before = _as_increment(snapshot), _as_increment(previous)
        hist_before = before["latency_hist"]
        return {
            **{k: max(0, now_inc[k] - before[k]) for k in COUNTERS},
            "latency_hist": [
                max(0, n - (hist_before[i] if i < len(hist_before) else 0))
                for i, n in enumerate(now_inc["latency_hist"])
            ],
            "class_counts": {
                label: n - before["class_counts"].get(label, 0)
                for label, n in now_inc["class_counts"].items()
                if n > before["class_counts"].get(label, 0)
            },
        }

    def keep_only(self, keys: set[str]) -> None:
        """Forget containers that are gone."""
        for key in set(self._last) - keys:
            del self._last[key]
