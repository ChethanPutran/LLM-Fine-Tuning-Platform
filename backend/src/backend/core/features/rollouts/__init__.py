"""Staged rollouts of a newer model version onto a deployment (d21 Rollout, D22 §3.4).

- ``plans``: default stages per strategy, default guardrails, validation;
- ``traffic``: the candidate container and the share of requests the replicas forward to it;
- ``guardrails``: checks of the candidate's own metric buckets;
- ``engine``: transitions (start, advance, complete, roll back); ``controller``: the per-minute decisions;
- ``service``: the Rollout screen's operations; ``store``: the tables (revision 0016).
"""

from backend.core.features.rollouts.controller import RolloutController
from backend.core.features.rollouts.engine import RolloutEngine
from backend.core.features.rollouts.service import RolloutConflictError, RolloutError, RolloutService
from backend.core.features.rollouts.store import (
    RolloutNotFoundError,
    RolloutStore,
    get_rollout_store,
    reset_rollout_store,
)
from backend.core.features.rollouts.traffic import DockerTraffic, TrafficControl, TrafficError

__all__ = [
    "DockerTraffic",
    "RolloutConflictError",
    "RolloutController",
    "RolloutEngine",
    "RolloutError",
    "RolloutNotFoundError",
    "RolloutService",
    "RolloutStore",
    "TrafficControl",
    "TrafficError",
    "get_rollout_store",
    "reset_rollout_store",
]
