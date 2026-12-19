"""The ``automations`` and ``automation_runs`` tables (Alembic revision 0017)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from backend.core.platform.sql_store import SqlStore, aware, default_url

AUTOMATION_PREFIX = "au_"
RUN_PREFIX = "atr_"


class AutomationNotFoundError(LookupError):
    """No automation with that id in the project."""


class AutomationConflictError(ValueError):
    """The automation was saved from an older revision than the stored one."""


class _Base(DeclarativeBase):
    pass


class AutomationRow(_Base):
    __tablename__ = "automations"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(255))
    enabled: Mapped[bool] = mapped_column(Boolean)
    revision: Mapped[int] = mapped_column(Integer)
    run_as: Mapped[str] = mapped_column(String(64))
    trigger: Mapped[dict[str, Any]] = mapped_column(JSON)
    conditions: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    actions: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_fired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_by_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AutomationRunRow(_Base):
    __tablename__ = "automation_runs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    automation_id: Mapped[str] = mapped_column(String(32), ForeignKey("automations.id", ondelete="CASCADE"))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    trigger_summary: Mapped[str] = mapped_column(Text)
    execution_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    result: Mapped[str] = mapped_column(String(16))
    result_text: Mapped[str] = mapped_column(Text)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)


def _when(value: datetime | None) -> datetime | None:
    return aware(value) if value is not None else None


def _automation(row: AutomationRow) -> dict[str, Any]:
    return {
        "id": row.id,
        "project_id": row.project_id,
        "name": row.name,
        "enabled": row.enabled,
        "revision": row.revision,
        "run_as": row.run_as,
        "trigger": row.trigger,
        "conditions": list(row.conditions or []),
        "actions": list(row.actions or []),
        "last_checked_at": _when(row.last_checked_at),
        "last_fired_at": _when(row.last_fired_at),
        "created_by_id": row.created_by_id,
        "created_by_name": row.created_by_name,
        "created_at": aware(row.created_at),
        "updated_at": aware(row.updated_at),
    }


def _run(row: AutomationRunRow) -> dict[str, Any]:
    return {
        "id": row.id,
        "automation_id": row.automation_id,
        "started_at": aware(row.started_at),
        "trigger_summary": row.trigger_summary,
        "execution_id": row.execution_id,
        "result": row.result,
        "result_text": row.result_text,
        "duration_seconds": row.duration_seconds,
    }


FIELDS = ("name", "enabled", "trigger", "conditions", "actions")


class AutomationStore(SqlStore):
    """Automations per project and their run history."""

    async def list_automations(self, project_id: str | None = None, enabled_only: bool = False) -> list[dict[str, Any]]:
        """Automations (of one project, or all), oldest first."""
        await self.ready()
        query = select(AutomationRow).order_by(AutomationRow.created_at)
        if project_id is not None:
            query = query.where(AutomationRow.project_id == project_id)
        if enabled_only:
            query = query.where(AutomationRow.enabled.is_(True))
        async with self._session() as session:
            return [_automation(r) for r in (await session.execute(query)).scalars()]

    async def get(self, project_id: str, automation_id: str) -> dict[str, Any]:
        """One automation; AutomationNotFoundError when unknown or another project's."""
        await self.ready()
        async with self._session() as session:
            row = await session.get(AutomationRow, automation_id)
        if row is None or row.project_id != project_id:
            raise AutomationNotFoundError(f"No automation {automation_id!r} in this project")
        return _automation(row)

    async def create(
        self, project_id: str, fields: dict[str, Any], run_as: str, actor: dict[str, Any] | None
    ) -> dict[str, Any]:
        """Store a new automation (revision 1)."""
        await self.ready()
        now = datetime.now(UTC)
        row = AutomationRow(
            id=f"{AUTOMATION_PREFIX}{uuid.uuid4().hex[:12]}",
            project_id=project_id,
            revision=1,
            run_as=run_as,
            created_by_id=(actor or {}).get("user_id"),
            created_by_name=(actor or {}).get("name"),
            created_at=now,
            updated_at=now,
            **{k: fields[k] for k in FIELDS},
        )
        async with self._session() as session, session.begin():
            session.add(row)
        return _automation(row)

    async def update(
        self, project_id: str, automation_id: str, fields: dict[str, Any], base_revision: int | None
    ) -> dict[str, Any]:
        """Change fields; with ``base_revision`` it must be the stored revision (AutomationConflictError)."""
        await self.ready()
        async with self._session() as session, session.begin():
            row = await session.get(AutomationRow, automation_id, with_for_update=True)
            if row is None or row.project_id != project_id:
                raise AutomationNotFoundError(f"No automation {automation_id!r} in this project")
            if base_revision is not None and row.revision != base_revision:
                raise AutomationConflictError(
                    f"The automation was saved by someone else (revision {row.revision}, yours {base_revision}); "
                    "reload it and apply your change again"
                )
            for key, value in fields.items():
                setattr(row, key, value)
            row.revision += 1
            row.updated_at = datetime.now(UTC)
        return _automation(row)

    async def delete(self, project_id: str, automation_id: str) -> None:
        """Delete an automation and its runs."""
        await self.ready()
        async with self._session() as session, session.begin():
            row = await session.get(AutomationRow, automation_id)
            if row is None or row.project_id != project_id:
                raise AutomationNotFoundError(f"No automation {automation_id!r} in this project")
            for run in (
                await session.execute(select(AutomationRunRow).where(AutomationRunRow.automation_id == automation_id))
            ).scalars():
                await session.delete(run)
            await session.delete(row)

    async def mark(self, automation_id: str, checked: datetime, fired: bool) -> None:
        """Record a trigger check (and a firing); not a revision."""
        await self.ready()
        async with self._session() as session, session.begin():
            row = await session.get(AutomationRow, automation_id)
            if row is not None:
                row.last_checked_at = checked
                if fired:
                    row.last_fired_at = checked

    async def add_run(self, automation_id: str, trigger_summary: str, result: str, text: str) -> dict[str, Any]:
        """Start a run record."""
        await self.ready()
        row = AutomationRunRow(
            id=f"{RUN_PREFIX}{uuid.uuid4().hex[:12]}",
            automation_id=automation_id,
            started_at=datetime.now(UTC),
            trigger_summary=trigger_summary,
            result=result,
            result_text=text,
        )
        async with self._session() as session, session.begin():
            session.add(row)
        return _run(row)

    async def update_run(self, run_id: str, **changes: Any) -> dict[str, Any]:
        """Change a run record (execution_id, result, result_text, duration_seconds)."""
        await self.ready()
        async with self._session() as session, session.begin():
            row = await session.get(AutomationRunRow, run_id)
            if row is None:
                raise AutomationNotFoundError(f"No automation run {run_id!r}")
            for key, value in changes.items():
                setattr(row, key, value)
        return _run(row)

    async def runs(self, automation_id: str, limit: int, before: datetime | None = None) -> list[dict[str, Any]]:
        """Runs, newest first, started before ``before``."""
        await self.ready()
        query = select(AutomationRunRow).where(AutomationRunRow.automation_id == automation_id)
        if before is not None:
            query = query.where(AutomationRunRow.started_at < before)
        query = query.order_by(AutomationRunRow.started_at.desc()).limit(limit)
        async with self._session() as session:
            return [_run(r) for r in (await session.execute(query)).scalars()]

    async def running(self) -> list[dict[str, Any]]:
        """Runs still waiting for their pipeline run, across projects."""
        await self.ready()
        query = select(AutomationRunRow).where(AutomationRunRow.result == "running")
        async with self._session() as session:
            return [_run(r) for r in (await session.execute(query)).scalars()]

    async def notified_runs(self, project_id: str, limit: int) -> list[dict[str, Any]]:
        """Finished (not skipped) runs of the project's automations that have a ``notify`` action, newest first,
        with the automation's name (the in-app notifications)."""
        names = {
            a["id"]: a["name"]
            for a in await self.list_automations(project_id)
            if any(x["type"] == "notify" for x in a["actions"])
        }
        if not names:
            return []
        await self.ready()
        query = (
            select(AutomationRunRow)
            .where(AutomationRunRow.automation_id.in_(names), AutomationRunRow.result.not_in(("running", "skipped")))
            .order_by(AutomationRunRow.started_at.desc())
            .limit(limit)
        )
        async with self._session() as session:
            rows = (await session.execute(query)).scalars().all()
        return [{**_run(r), "automation_name": names[r.automation_id]} for r in rows]

    async def automation(self, automation_id: str) -> dict[str, Any] | None:
        """An automation by id, any project (the scheduler)."""
        await self.ready()
        async with self._session() as session:
            row = await session.get(AutomationRow, automation_id)
        return _automation(row) if row is not None else None


_store: AutomationStore | None = None


def get_automation_store() -> AutomationStore:
    """The store for the configured run-store database."""
    global _store
    url = default_url()
    if _store is None or _store.url != url:
        _store = AutomationStore(url)
    return _store


async def reset_automation_store() -> None:
    """Tests and shutdown: drop the cached store."""
    global _store
    if _store is not None:
        await _store.close()
    _store = None
