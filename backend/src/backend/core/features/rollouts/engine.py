"""State changes of a rollout: start the candidate, advance a stage, complete, roll back.

Statuses: ``running`` (stages advance by themselves), ``paused`` (the split holds, no stage advances), and the final
``completed``, ``rolled_back`` and ``failed``. Stage statuses: ``pending``, ``current``, ``done``. While the candidate
container starts no stage is current and no traffic is split; the first stage becomes current when it is healthy.

Completing makes the candidate version ``production`` in the registry (which archives the previous production
version). Rolling back sends all traffic to the replicas again and removes the candidate container.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

from backend.core.features.deployment.deployments import Deployments
from backend.core.features.monitoring import MonitoringStore
from backend.core.features.registry.store import PRODUCTION, RegistryError, RegistryStore
from backend.core.features.rollouts.plans import keep_note
from backend.core.features.rollouts.store import RolloutStore
from backend.core.features.rollouts.traffic import TrafficControl, TrafficError

logger = logging.getLogger(__name__)

ROLLBACK_SEVERITY = "critical"

# Rollouts whose candidate start must stop (rolled back while the image was building); read from a worker thread.
_CANCELLED: set[str] = set()
# Candidate starts in flight, kept so the tasks are not garbage collected.
_TASKS: set[asyncio.Task[None]] = set()
# Rollouts whose candidate start runs in this process (a rollout starting without one was cut off by a restart).
_STARTING: set[str] = set()
INTERRUPTED_NOTE = (
    "The candidate did not start: the platform restarted while it was being built. Start the rollout again."
)


def final_note(rollout: dict[str, Any], position: int) -> str | None:
    """The note a stage shows once it runs: the last stage tells how long the baseline is kept."""
    if position != len(rollout["stages"]) - 1:
        return None
    return keep_note(rollout["baseline_version"], rollout["keep_baseline_days"])


def minute_floor(moment: datetime) -> datetime:
    """The start of the metric bucket (minute) ``moment`` falls in: windows over buckets start there, so the minute a
    stage began is counted."""
    return moment.replace(second=0, microsecond=0)


def current_stage(rollout: dict[str, Any]) -> dict[str, Any] | None:
    """The current stage, or None while the candidate starts (or after the end)."""
    return next((s for s in rollout["stages"] if s["status"] == "current"), None)


class RolloutEngine:
    """Applies rollout transitions to the store, the traffic split, the registry and the alert log."""

    def __init__(
        self,
        store: RolloutStore,
        deployments: Deployments,
        registry: RegistryStore,
        monitoring: MonitoringStore,
        traffic: TrafficControl,
    ) -> None:
        self.store = store
        self.deployments = deployments
        self.registry = registry
        self.monitoring = monitoring
        self.traffic = traffic

    async def _step(self, rollout: dict[str, Any]) -> dict[str, Any]:
        return await self.deployments.step(rollout["project_id"], rollout["deployment_id"])

    def launch(self, rollout: dict[str, Any], model_uri: str) -> None:
        """Start the candidate in the background (the image build can take minutes)."""
        rollout_id = rollout["rollout_id"]
        _STARTING.add(rollout_id)
        task = asyncio.create_task(self.start(rollout, model_uri))
        _TASKS.add(task)
        task.add_done_callback(_TASKS.discard)
        task.add_done_callback(lambda _: _STARTING.discard(rollout_id))

    @staticmethod
    def starting(rollout_id: str) -> bool:
        """Whether this process is still starting the rollout's candidate."""
        return rollout_id in _STARTING

    async def fail_interrupted(self, rollout: dict[str, Any], now: datetime) -> dict[str, Any]:
        """A rollout whose candidate start was cut off (the platform restarted): mark it failed, remove leftovers."""
        try:
            await self.traffic.stop_candidate(await self._step(rollout), rollout["candidate_version"])
        except (TrafficError, LookupError) as exc:
            logger.warning("Rollout %s: could not remove its candidate: %s", rollout["rollout_id"], exc)
        return await self.store.update(
            rollout["rollout_id"],
            {"status": "failed", "ended_at": now, "candidate_percent": 0},
            {0: {"note": INTERRUPTED_NOTE}},
        )

    async def start(self, rollout: dict[str, Any], model_uri: str) -> None:
        """Start the candidate, then make the first stage current and split its share of the traffic."""
        rollout_id, version = rollout["rollout_id"], rollout["candidate_version"]
        try:
            step = await self._step(rollout)
            await self.traffic.start_candidate(step, version, model_uri, lambda: rollout_id in _CANCELLED)
            latest = await self.store.get(rollout_id)
            if rollout_id in _CANCELLED or latest["status"] not in ("running", "paused"):
                await self.traffic.stop_candidate(step, version)
                return
            first = latest["stages"][0]
            await self.traffic.set_split(step, version, first["percent"])
        except (TrafficError, LookupError, OSError) as exc:
            logger.warning("Rollout %s could not start its candidate: %s", rollout_id, exc)
            await self.store.update(
                rollout_id,
                {"status": "failed", "ended_at": datetime.now(UTC), "candidate_percent": 0},
                {0: {"note": f"The candidate did not start: {exc}"}},
            )
            return
        finally:
            _CANCELLED.discard(rollout_id)
        await self.store.update(
            rollout_id,
            {"candidate_percent": first["percent"]},
            {0: {"status": "current", "started_at": datetime.now(UTC), "note": final_note(latest, 0)}},
        )
        logger.info("Rollout %s: v%s serves %s%% of the traffic", rollout_id, version, first["percent"])

    async def advance(self, rollout: dict[str, Any], now: datetime) -> dict[str, Any]:
        """Move to the next stage now; completes the rollout from its last stage."""
        stage = current_stage(rollout)
        if stage is None:
            raise TrafficError("The candidate is still starting; there is no stage to advance from")
        position = stage["position"]
        if position == len(rollout["stages"]) - 1:
            return await self.complete(rollout, now)
        following = rollout["stages"][position + 1]
        step = await self._step(rollout)
        await self.traffic.set_split(step, rollout["candidate_version"], following["percent"])
        return await self.store.update(
            rollout["rollout_id"],
            {"candidate_percent": following["percent"]},
            {position: {"status": "done"}, position + 1: {"status": "current", "started_at": now}},
        )

    async def complete(self, rollout: dict[str, Any], now: datetime) -> dict[str, Any]:
        """All traffic to the candidate for good; the candidate version becomes production."""
        step = await self._step(rollout)
        await self.traffic.set_split(step, rollout["candidate_version"], 100)
        stages = {s["position"]: {"status": "done"} for s in rollout["stages"] if s["status"] != "done"}
        done = await self.store.update(
            rollout["rollout_id"], {"status": "completed", "ended_at": now, "candidate_percent": 100}, stages
        )
        try:
            await self.registry.update_version(
                rollout["project_id"], rollout["model_name"], rollout["candidate_version"], stage=PRODUCTION
            )
        except RegistryError as exc:
            logger.warning("Rollout %s completed but the registry was not updated: %s", rollout["rollout_id"], exc)
        logger.info("Rollout %s completed: v%s serves all traffic", rollout["rollout_id"], rollout["candidate_version"])
        return done

    async def rollback(self, rollout: dict[str, Any], now: datetime, reason: str | None = None) -> dict[str, Any]:
        """All traffic back to the replicas and the candidate removed; ``reason`` marks an automatic rollback."""
        rollout_id = rollout["rollout_id"]
        stage = current_stage(rollout)
        if stage is None:
            _CANCELLED.add(rollout_id)  # the candidate is still starting: its task stops and removes it
        try:
            step = await self._step(rollout)
            if stage is not None:
                await self.traffic.set_split(step, rollout["candidate_version"], 0)
                await self.traffic.stop_candidate(step, rollout["candidate_version"])
        except (TrafficError, LookupError) as exc:  # roll back in the record anyway; the next tick retries the split
            logger.error("Rollout %s: could not reset the traffic split: %s", rollout_id, exc)
        note = f"Rolled back automatically: {reason}" if reason else "Rolled back"
        position = stage["position"] if stage else 0
        done = await self.store.update(
            rollout_id,
            {"status": "rolled_back", "ended_at": now, "candidate_percent": 0},
            {position: {"note": note}},
        )
        if reason:  # recorded as a deployment alert, which is how the team hears of it (ISS-0171)
            await self.monitoring.add_alert(
                rollout["project_id"],
                rollout["deployment_id"],
                None,
                ROLLBACK_SEVERITY,
                f"Rollout of v{rollout['candidate_version']} rolled back automatically: {reason}",
                now,
                now,
            )
        return done
