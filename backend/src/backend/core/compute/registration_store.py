"""Machine registration tokens (D22 §3.6, table ``machine_registrations``, migration 0018).

A token is created by an admin, stored only as its SHA-256 hash with an expiry, and redeemed once: redeeming records
when and by which machine. The plain token is never stored.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from sqlalchemy import DateTime, String, select, update
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.pipeline_engine.run_store import Base


class MachineRegistrationRow(Base):
    __tablename__ = "machine_registrations"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(80), unique=True)
    created_by_id: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    machine_id: Mapped[str | None] = mapped_column(String(255), nullable=True)


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


class RegistrationStore:
    """Async store of registration tokens; the schema is migrated on first use."""

    def __init__(self, url: str) -> None:
        self.url = url
        self._engine: AsyncEngine = create_async_engine(url, future=True)
        self._session = async_sessionmaker(self._engine, expire_on_commit=False)
        self._ready = False
        self._lock = asyncio.Lock()

    async def ready(self) -> None:
        """Migrate the schema once."""
        if self._ready:
            return
        async with self._lock:
            if not self._ready:
                from backend.core.pipeline_engine.run_store import migrate

                async with self._engine.begin() as conn:
                    await conn.run_sync(migrate)
                self._ready = True

    async def close(self) -> None:
        await self._engine.dispose()

    async def add(self, registration_id: str, token_hash: str, created_by_id: str, expires_at: datetime) -> None:
        """Store a new token hash."""
        await self.ready()
        async with self._session() as session, session.begin():
            session.add(
                MachineRegistrationRow(
                    id=registration_id,
                    token_hash=token_hash,
                    created_by_id=created_by_id[:255],
                    created_at=datetime.now(UTC),
                    expires_at=expires_at,
                )
            )

    async def redeem(self, token_hash: str, machine_id: str, now: datetime | None = None) -> str | None:
        """Mark the token used by ``machine_id``. Returns None on success, else why it was refused (unknown, expired,
        already used by another machine). A machine that redeems its own token again is accepted (worker restart)."""
        await self.ready()
        now = now or datetime.now(UTC)
        async with self._session() as session, session.begin():
            row = (
                await session.execute(
                    select(MachineRegistrationRow).where(MachineRegistrationRow.token_hash == token_hash)
                )
            ).scalar_one_or_none()
            if row is None:
                return "unknown join token"
            if row.used_at is not None:
                return None if row.machine_id == machine_id else "join token was already used by another machine"
            if _aware(row.expires_at) <= now:
                return "join token has expired; register the machine again"
            # The guard on used_at makes the redeem atomic when two workers race for one token.
            result = await session.execute(
                update(MachineRegistrationRow)
                .where(MachineRegistrationRow.id == row.id, MachineRegistrationRow.used_at.is_(None))
                .values(used_at=now, machine_id=machine_id[:255])
            )
            if not result.rowcount:
                return "join token was already used by another machine"
        return None

    async def registered_machines(self) -> set[str]:
        """Machines that joined with a token."""
        await self.ready()
        async with self._session() as session:
            rows = await session.execute(
                select(MachineRegistrationRow.machine_id).where(MachineRegistrationRow.machine_id.is_not(None))
            )
            return {str(m) for m in rows.scalars()}


_store: RegistrationStore | None = None


def get_registration_store() -> RegistrationStore:
    """The process-wide store on the run-store database (re-created when RUN_STORE_URL changes, as in tests)."""
    global _store
    from backend.core.pipeline_engine.run_store import default_url

    url = default_url()
    if _store is None or _store.url != url:
        _store = RegistrationStore(url)
    return _store


async def reset_registration_store() -> None:
    global _store
    if _store is not None:
        await _store.close()
    _store = None
