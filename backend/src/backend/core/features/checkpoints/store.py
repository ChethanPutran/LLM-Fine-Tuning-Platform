"""Per-project settings (table ``project_settings``, migration 0013): one row per project, a column per setting.

Today the only setting is the checkpoint retention policy; a project without a row (or with a null policy) uses
``DEFAULT_POLICY``.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.engines.ml.training.retention import DEFAULT_POLICY, RetentionPolicy
from backend.core.platform.database.base import Base
from backend.core.platform.db import MigratedStore

logger = logging.getLogger(__name__)


class ProjectSettingsRow(Base):
    __tablename__ = "project_settings"

    project_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    checkpoint_retention: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_by: Mapped[str | None] = mapped_column(String(255), nullable=True)


def _policy(stored: dict[str, Any] | None) -> RetentionPolicy:
    if not stored:
        return DEFAULT_POLICY
    try:
        return RetentionPolicy(
            keep_best=int(stored["keep_best"]),
            metric=str(stored["metric"]),
            mode="min" if stored["mode"] == "min" else "max",
            keep_last=bool(stored["keep_last"]),
        )
    except (KeyError, TypeError, ValueError):
        logger.warning("Ignoring a malformed checkpoint retention policy: %s", stored)
        return DEFAULT_POLICY


class ProjectSettingsStore(MigratedStore):
    """Read and write a project's settings row."""

    async def retention(self, project_id: str) -> RetentionPolicy:
        """The project's checkpoint retention policy (the default when none was saved)."""
        await self.ready()
        async with self._session() as session:
            row = await session.get(ProjectSettingsRow, project_id)
            return _policy(row.checkpoint_retention if row else None)

    async def set_retention(self, project_id: str, policy: RetentionPolicy, user: str | None) -> RetentionPolicy:
        """Save the project's checkpoint retention policy."""
        await self.ready()
        now = datetime.now(UTC)
        async with self._session() as session, session.begin():
            row = await session.get(ProjectSettingsRow, project_id)
            if row is None:
                row = ProjectSettingsRow(project_id=project_id, updated_at=now)
                session.add(row)
            row.checkpoint_retention = policy.to_dict()
            row.updated_at = now
            row.updated_by = user
        logger.info("Checkpoint retention of project %s set to %s", project_id, policy.label())
        return policy


_store: ProjectSettingsStore | None = None


def get_project_settings_store() -> ProjectSettingsStore:
    """The process's store on the current run-store database."""
    global _store
    from backend.core.platform.database.base import default_url

    url = default_url()
    if _store is None or _store.url != url:  # RUN_STORE_URL changed (tests point it at a temporary database)
        _store = ProjectSettingsStore(url)
    return _store


async def reset_project_settings_store() -> None:
    """Tests and shutdown: drop the cached store."""
    global _store
    if _store is not None:
        await _store.close()
    _store = None
