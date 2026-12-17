"""Durable pipeline-run history (ISS-0004, d16 migration step 1).

Executions live in the orchestrator's memory while they run; this store keeps a JSON snapshot of each one (the same
shape ``/pipelines/executions`` returns) so the Runs and Logs tabs survive a restart. It is a SQL table behind
SQLAlchemy's async engine: SQLite under ``RUNTIME_PATH`` by default, Postgres when ``RUN_STORE_URL`` says so
(``postgresql+asyncpg://user:password@host/db``).

Runs that were still going when the process stopped are marked ``interrupted`` at startup: their steps cannot be
resumed yet (d15).
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Index, String, Text, delete, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

logger = logging.getLogger(__name__)

UNFINISHED = ("created", "running", "paused", "pending")
INTERRUPTED = "interrupted"


class _Base(DeclarativeBase):
    pass


class PipelineRun(_Base):
    __tablename__ = "pipeline_runs"

    execution_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    pipeline_name: Mapped[str] = mapped_column(String(255), default="")
    status: Mapped[str] = mapped_column(String(32), index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSON)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    __table_args__ = (Index("ix_pipeline_runs_started_at", "started_at"),)


def _parse_time(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


class RunStore:
    """Async store of run snapshots. Failures are logged and never break a running pipeline."""

    def __init__(self, url: str) -> None:
        self.url = url
        self._engine: AsyncEngine = create_async_engine(url, future=True)
        self._session = async_sessionmaker(self._engine, expire_on_commit=False)

    async def start(self) -> int:
        """Create the table if needed and mark runs left unfinished by a previous process; returns that count."""
        async with self._engine.begin() as conn:
            await conn.run_sync(_Base.metadata.create_all)
        async with self._session() as session, session.begin():
            result = await session.execute(
                update(PipelineRun)
                .where(PipelineRun.status.in_(UNFINISHED))
                .values(status=INTERRUPTED, ended_at=datetime.now(UTC), updated_at=datetime.now(UTC))
            )
        count = result.rowcount or 0
        if count:
            logger.warning("Marked %d run(s) from a previous server process as interrupted", count)
        return count

    async def close(self) -> None:
        await self._engine.dispose()

    async def save(self, snapshot: dict[str, Any]) -> None:
        """Insert or replace one run's snapshot (the dict ``list_executions`` produces)."""
        execution_id = str(snapshot.get("execution_id") or "")
        if not execution_id:
            return
        data = json.loads(json.dumps(snapshot, default=str))  # plain JSON: datetimes, UUIDs, enums
        try:
            async with self._session() as session, session.begin():
                row = await session.get(PipelineRun, execution_id)
                if row is None:
                    row = PipelineRun(execution_id=execution_id)
                    session.add(row)
                row.pipeline_name = str(data.get("pipeline_name") or "")[:255]
                row.status = str(data.get("status") or "created")[:32]
                row.started_at = _parse_time(data.get("started_at"))
                row.ended_at = _parse_time(data.get("ended_at"))
                row.error = data.get("error")
                row.snapshot = data
                row.updated_at = datetime.now(UTC)
        except SQLAlchemyError as exc:
            logger.error("Could not save run %s to the run store: %s", execution_id, exc)

    async def list(self, limit: int = 20, exclude: set[str] | None = None) -> list[dict[str, Any]]:
        """Stored snapshots, newest first, skipping ``exclude`` (runs the caller already has in memory)."""
        exclude = exclude or set()
        try:
            async with self._session() as session:
                rows = await session.execute(
                    select(PipelineRun).order_by(PipelineRun.started_at.desc()).limit(limit + len(exclude))
                )
                runs = []
                for row in rows.scalars():
                    if row.execution_id in exclude:
                        continue
                    runs.append(
                        {
                            **row.snapshot,
                            "status": row.status,
                            "ended_at": _iso(row.ended_at),
                            "control": None,
                            "stored": True,
                        }
                    )
                return runs[:limit]
        except SQLAlchemyError as exc:
            logger.error("Could not read the run store: %s", exc)
            return []

    async def get(self, execution_id: str) -> dict[str, Any] | None:
        async with self._session() as session:
            row = await session.get(PipelineRun, execution_id)
            return {**row.snapshot, "status": row.status, "stored": True} if row else None

    async def delete(self, execution_id: str) -> bool:
        async with self._session() as session, session.begin():
            result = await session.execute(delete(PipelineRun).where(PipelineRun.execution_id == execution_id))
        return bool(result.rowcount)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def default_url() -> str:
    from backend.core.config import settings

    if settings.RUN_STORE_URL:
        return settings.RUN_STORE_URL
    return f"sqlite+aiosqlite:///{settings.RUNTIME_PATH / 'runs.db'}"
