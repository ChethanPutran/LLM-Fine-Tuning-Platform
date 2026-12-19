"""What the checkpoint routes call: the project's retention policy (read, validated write) and the policy as the
Checkpoints screen and the training handler use it."""

from __future__ import annotations

from typing import Any

from backend.core.engines.ml.training.retention import RetentionPolicy
from backend.core.features.checkpoints.store import ProjectSettingsStore
from backend.core.pipeline.engine.run_insights import METRIC_LABELS

MAX_KEEP_BEST = 50


class RetentionPolicyError(ValueError):
    """A retention policy with invalid values; the message says what to change."""


class CheckpointService:
    """Per-project checkpoint retention."""

    def __init__(self, store: ProjectSettingsStore) -> None:
        self.store = store

    async def policy(self, project_id: str) -> RetentionPolicy:
        """The project's policy (the default when none was saved)."""
        return await self.store.retention(project_id)

    async def retention(self, project_id: str) -> dict[str, Any]:
        """The policy as the ``CheckpointRetentionPolicy`` contract; no checkpoint quota exists, so it is null."""
        return {**(await self.policy(project_id)).to_dict(), "quota_bytes": None}

    async def set_retention(self, project_id: str, body: dict[str, Any], user: str | None) -> dict[str, Any]:
        """Validate and save the policy; ``quota_bytes`` is read only and ignored."""
        keep_best = int(body["keep_best"])
        if not 0 <= keep_best <= MAX_KEEP_BEST:
            raise RetentionPolicyError(f"keep_best must be between 0 and {MAX_KEEP_BEST}")
        metric = str(body["metric"])
        if metric not in METRIC_LABELS:
            raise RetentionPolicyError(f"Unknown metric {metric!r}; use one of {', '.join(METRIC_LABELS)}")
        policy = RetentionPolicy(
            keep_best=keep_best,
            metric=metric,
            mode="min" if body["mode"] == "min" else "max",
            keep_last=bool(body["keep_last"]),
        )
        await self.store.set_retention(project_id, policy, user)
        return {**policy.to_dict(), "quota_bytes": None}
