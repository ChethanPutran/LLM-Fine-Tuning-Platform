"""Route dependencies of the evaluate-and-ship screens: the run store and the services built on it."""

from __future__ import annotations

from functools import partial

from fastapi import Depends, HTTPException, status

from backend.core.features.deployment.deployments import Deployments
from backend.core.features.evaluation.reports import EvaluationReports
from backend.core.features.inference.jobs import BatchJobs
from backend.core.features.monitoring import (
    MetricsCollector,
    MonitoringService,
    MonitoringStore,
    get_monitoring_store,
    traffic_24h,
)
from backend.core.features.registry.service import ModelRegistry
from backend.core.features.registry.store import RegistryStore, get_registry_store
from backend.core.features.rollouts import (
    DockerTraffic,
    RolloutController,
    RolloutEngine,
    RolloutService,
    RolloutStore,
    TrafficControl,
    get_rollout_store,
)
from backend.core.pipeline.engine.run_store import RunStore


def get_run_store() -> RunStore:
    from backend.dependencies.controller import get_orchestrator

    store = get_orchestrator().run_store
    if store is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Run history is unavailable (the run store did not start; see the server log)",
        )
    return store


def get_registry() -> RegistryStore:
    return get_registry_store()


def get_reports(
    run_store: RunStore = Depends(get_run_store), registry: RegistryStore = Depends(get_registry)
) -> EvaluationReports:
    return EvaluationReports(run_store, registry)


def get_model_registry(
    run_store: RunStore = Depends(get_run_store),
    registry: RegistryStore = Depends(get_registry),
    reports: EvaluationReports = Depends(get_reports),
) -> ModelRegistry:
    return ModelRegistry(run_store, registry, reports)


def get_monitoring_store_dep() -> MonitoringStore:
    return get_monitoring_store()


def get_rollout_store_dep() -> RolloutStore:
    return get_rollout_store()


async def _active_rollout(store: RolloutStore, deployment_id: str) -> str | None:
    active = await store.active(deployment_id)
    return active[0]["rollout_id"] if active else None


def get_deployments(
    run_store: RunStore = Depends(get_run_store),
    registry: RegistryStore = Depends(get_registry),
    monitoring: MonitoringStore = Depends(get_monitoring_store_dep),
    rollouts: RolloutStore = Depends(get_rollout_store_dep),
) -> Deployments:
    """Deployments with their 24-hour traffic and active rollout filled in."""
    return Deployments(
        run_store, registry, traffic=partial(traffic_24h, monitoring), active_rollout=partial(_active_rollout, rollouts)
    )


def get_monitoring(
    store: MonitoringStore = Depends(get_monitoring_store_dep),
    deployments: Deployments = Depends(get_deployments),
    reports: EvaluationReports = Depends(get_reports),
) -> MonitoringService:
    return MonitoringService(store, deployments, reports)


def get_traffic(deployments: Deployments = Depends(get_deployments)) -> TrafficControl:
    return DockerTraffic(deployments)


def get_rollouts(
    store: RolloutStore = Depends(get_rollout_store_dep),
    deployments: Deployments = Depends(get_deployments),
    registry: RegistryStore = Depends(get_registry),
    monitoring: MonitoringStore = Depends(get_monitoring_store_dep),
    traffic: TrafficControl = Depends(get_traffic),
) -> RolloutService:
    engine = RolloutEngine(store, deployments, registry, monitoring, traffic)
    return RolloutService(store, engine, deployments, registry, monitoring, traffic)


def build_collector() -> MetricsCollector | None:
    """The metrics collector with the rollout controller as its hook (``main.py``); None without a run store."""
    from backend.core.platform.config import settings
    from backend.dependencies.controller import get_orchestrator

    run_store = get_orchestrator().run_store
    if run_store is None:
        return None
    registry = get_registry_store()
    monitoring = get_monitoring_store()
    deployments = Deployments(run_store, registry)
    engine = RolloutEngine(get_rollout_store(), deployments, registry, monitoring, DockerTraffic(deployments))
    return MetricsCollector(
        deployments,
        EvaluationReports(run_store, registry),
        monitoring,
        interval_seconds=settings.MONITORING_INTERVAL_SECONDS,
        after_tick=[RolloutController(engine).tick],
    )


def get_batch_jobs(
    run_store: RunStore = Depends(get_run_store), registry: RegistryStore = Depends(get_registry)
) -> BatchJobs:
    return BatchJobs(run_store, registry)


def page_offset(cursor: str | None) -> int:
    """The position a page cursor stands for (these lists page by offset; the cursor is opaque to clients)."""
    if not cursor:
        return 0
    if not cursor.isdigit():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid cursor")
    return int(cursor)
