"""The metrics collector: every minute, scrape each running model container and file the increments.

Design (d21 Monitoring, docs/design/d22 §3.4): the model servers keep cumulative counters and serve them on
``GET /metrics`` (``core/engines/ml/serving/metrics.py``); this collector pulls them. Pulling keeps the containers free of
platform credentials and addresses, survives missed scrapes (counters are cumulative) and needs no queue.

One tick (``collect_once``):

1. list the model containers (``Deployments.containers``; the deployer or the deploy runner) and the deployment steps
   of every project;
2. for each running container, fetch ``/metrics`` in a worker thread, take the increment since the last tick
   (``CounterTracker``) and add it to the minute bucket of (deployment, model version). A replica serves the deployment's
   registered version; a rollout candidate carries its version as a label. Forwards a replica could not deliver are
   booked as candidate errors;
3. measure prediction drift every ``drift.EVERY_MINUTES`` (``drift.py``) and evaluate the alert rules (``alerts.py``);
4. run the ``after_tick`` hooks (the rollout controller), and once an hour drop buckets older than the retention.

Only the API process runs it (started in ``main.py``'s lifespan): one collector per platform (ISS-0166).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.exc import SQLAlchemyError

from backend.core.features.deployment.deployments import (
    CANDIDATE_ROLE,
    DeploymentRequestError,
    Deployments,
    api_key_for,
    container_url,
)
from backend.core.features.evaluation.reports import EvaluationReports
from backend.core.features.monitoring import alerts, drift
from backend.core.features.monitoring.histogram import empty
from backend.core.features.monitoring.scrape import CounterTracker, ScrapeError, fetch_metrics
from backend.core.features.monitoring.store import MonitoringStore
from backend.core.features.registry.model_files import model_uri_of

logger = logging.getLogger(__name__)

INTERVAL_SECONDS = 60
RETENTION_DAYS = 30
RETENTION_EVERY = timedelta(hours=1)
REFERENCE_TTL = timedelta(minutes=10)

Hook = Callable[[datetime], Awaitable[None]]
Fetch = Callable[[str, str], dict[str, Any]]


def minute_of(moment: datetime) -> datetime:
    """The start of the minute ``moment`` falls in (UTC)."""
    return moment.astimezone(UTC).replace(second=0, microsecond=0)


class MetricsCollector:
    """Scrapes model containers into ``deployment_metric_buckets``; also drives drift, alerts and the hooks."""

    def __init__(
        self,
        deployments: Deployments,
        reports: EvaluationReports,
        store: MonitoringStore,
        fetch: Fetch = fetch_metrics,
        interval_seconds: float = INTERVAL_SECONDS,
        after_tick: list[Hook] | None = None,
    ) -> None:
        self.deployments = deployments
        self.reports = reports
        self.store = store
        self.fetch = fetch
        self.interval_seconds = interval_seconds
        self.after_tick = after_tick or []
        self.tracker = CounterTracker(fresh_seconds=2 * interval_seconds)
        self._restart_counts: dict[str, int] = {}
        self._drift_measured: dict[str, datetime] = {}
        self._references: dict[tuple[str, str], tuple[datetime, dict[str, Any] | None]] = {}
        self._retention_done: datetime | None = None

    async def reference(self, project_id: str, model_uri: str, now: datetime) -> dict[str, Any] | None:
        """The drift reference of a model (cached for a few minutes: finding it reads report files)."""
        cached = self._references.get((project_id, model_uri))
        if cached and now - cached[0] < REFERENCE_TTL:
            return cached[1]
        found = await drift.reference(self.reports, project_id, model_uri)
        self._references[(project_id, model_uri)] = (now, found)
        return found

    async def collect_once(self, now: datetime | None = None) -> None:
        """One tick: scrape, file, measure drift, evaluate alerts, run the hooks."""
        now = now or datetime.now(UTC)
        containers = await self.deployments.containers()
        if containers is not None:
            steps = {str(s["job_id"]): s for s in await self.deployments.steps(None)}
            live: set[str] = set()
            for deployment_id, mine in containers.items():
                step = steps.get(deployment_id)
                if step is None or not step.get("project_id"):
                    continue
                restarted = await self._collect_deployment(step, mine, now, live)
                await self._watch(step, now, restarted)
            self.tracker.keep_only(live)
        for hook in self.after_tick:
            try:
                await hook(now)
            except (SQLAlchemyError, OSError, RuntimeError, ValueError) as exc:
                logger.error("Monitoring hook %s failed: %s", getattr(hook, "__qualname__", hook), exc)
        if self._retention_done is None or now - self._retention_done >= RETENTION_EVERY:
            await self.store.delete_buckets_before(now - timedelta(days=RETENTION_DAYS))
            self._retention_done = now

    async def _collect_deployment(
        self, step: dict[str, Any], containers: list[dict[str, Any]], now: datetime, live: set[str]
    ) -> list[str]:
        """Scrape one deployment's containers; returns the containers Docker restarted since the last tick."""
        deployment_id = str(step["job_id"])
        _, version = await self.deployments.served_version(str(step["project_id"]), step)
        try:
            key = api_key_for(step)
        except DeploymentRequestError as exc:
            logger.warning("Cannot scrape deployment %s: %s", deployment_id, exc)
            return []
        running = [c for c in containers if c.get("status") == "running"]
        candidates = {c.get("model_version") for c in running if c.get("role") == CANDIDATE_ROLE}
        restarted: list[str] = []
        unreachable_forwards = 0
        minute = minute_of(now)
        for container in running:
            name = str(container["container"])
            live.add(name)
            count = int(container.get("restart_count") or 0)
            if count > self._restart_counts.get(name, count):
                restarted.append(name)
            self._restart_counts[name] = count
            url = container_url(container)
            if url is None:
                continue
            try:
                snapshot = await asyncio.to_thread(self.fetch, url, key)
            except ScrapeError as exc:
                logger.debug("No metrics from %s: %s", name, exc)
                continue
            inc = self.tracker.increment(name, snapshot, now.timestamp())
            if inc is None:
                continue
            unreachable_forwards += inc["forward_errors"]
            served = container.get("model_version") if container.get("role") == CANDIDATE_ROLE else version
            if inc["requests"] or inc["class_counts"]:
                await self.store.add_to_bucket(
                    deployment_id,
                    served,
                    minute,
                    inc["requests"],
                    inc["errors"],
                    inc["latency_hist"],
                    inc["class_counts"],
                )
        if unreachable_forwards and len(candidates) == 1:
            (candidate,) = candidates
            await self.store.add_to_bucket(
                deployment_id, candidate, minute, unreachable_forwards, unreachable_forwards, empty(), {}
            )
        return restarted

    async def _watch(self, step: dict[str, Any], now: datetime, restarted: list[str]) -> None:
        """Drift (every few minutes) and alert rules of one deployment."""
        deployment_id, project_id = str(step["job_id"]), str(step["project_id"])
        last = self._drift_measured.get(deployment_id)
        if last is None or now - last >= timedelta(minutes=drift.EVERY_MINUTES):
            ref = await self.reference(project_id, model_uri_of(step), now)
            if ref is not None and await drift.measure(self.store, deployment_id, ref, now) is not None:
                self._drift_measured[deployment_id] = now
        await alerts.evaluate(self.store, project_id, deployment_id, now, restarted)


async def run_collector(build: Callable[[], MetricsCollector | None]) -> None:
    """Background task (``main.py``): a tick every interval until cancelled; a failed tick is logged and skipped.

    ``build`` returns the collector, or None while the run store is not available (then it is asked again)."""
    collector: MetricsCollector | None = None
    while True:
        collector = collector or build()
        if collector is not None:
            try:
                await collector.collect_once()
            except (SQLAlchemyError, OSError, RuntimeError, ValueError) as exc:
                logger.error("Metrics collection failed: %s", exc)
        await asyncio.sleep(collector.interval_seconds if collector else INTERVAL_SECONDS)
