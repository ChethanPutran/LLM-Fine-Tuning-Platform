"""Resource samples of running steps (table ``step_resource_samples``, migration 0013)."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Float, Index, Integer, String, select
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.platform.database.base import Base
from backend.core.platform.db import MigratedStore, utc

logger = logging.getLogger(__name__)

MAX_SAMPLES_SERVED = 600  # past this, samples are thinned evenly (the chart keeps its shape, first and last)
SAMPLE_FIELDS = ("step", "gpu_memory_gb", "gpu_util", "cpu_percent", "ram_gb")


class StepResourceSampleRow(Base):
    __tablename__ = "step_resource_samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    execution_id: Mapped[str] = mapped_column(String(64))
    node_id: Mapped[str] = mapped_column(String(128))
    t: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    step: Mapped[float | None] = mapped_column(Float, nullable=True)
    gpu_memory_gb: Mapped[float | None] = mapped_column(Float, nullable=True)
    gpu_util: Mapped[float | None] = mapped_column(Float, nullable=True)
    cpu_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    ram_gb: Mapped[float | None] = mapped_column(Float, nullable=True)

    __table_args__ = (Index("ix_step_resource_samples_execution_node_t", "execution_id", "node_id", "t"),)


def _thin(rows: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    if len(rows) <= limit:
        return rows
    stride = (len(rows) - 1) / (limit - 1)
    return [rows[round(i * stride)] for i in range(limit)]


class StepResourceStore(MigratedStore):
    """Append and read one step's samples."""

    async def add(self, execution_id: str, node_id: str, t: datetime, sample: dict[str, float | None]) -> None:
        """Store one sample (``sample`` holds the ``SAMPLE_FIELDS`` it measured)."""
        await self.ready()
        async with self._session() as session, session.begin():
            session.add(
                StepResourceSampleRow(
                    execution_id=execution_id,
                    node_id=node_id[:128],
                    t=t,
                    **{name: sample.get(name) for name in SAMPLE_FIELDS},
                )
            )

    async def samples(self, execution_id: str, node_id: str) -> list[dict[str, Any]]:
        """The step's samples, oldest first, at most ``MAX_SAMPLES_SERVED``."""
        await self.ready()
        async with self._session() as session:
            rows = (
                await session.execute(
                    select(StepResourceSampleRow)
                    .where(StepResourceSampleRow.execution_id == execution_id, StepResourceSampleRow.node_id == node_id)
                    .order_by(StepResourceSampleRow.t, StepResourceSampleRow.id)
                )
            ).scalars()
            found = [{"t": utc(r.t), **{name: getattr(r, name) for name in SAMPLE_FIELDS}} for r in rows]
        return _thin(found, MAX_SAMPLES_SERVED)


_store: StepResourceStore | None = None


def get_step_resource_store() -> StepResourceStore:
    """The process's store on the current run-store database."""
    global _store
    from backend.core.platform.database.base import default_url

    url = default_url()
    if _store is None or _store.url != url:  # RUN_STORE_URL changed (tests point it at a temporary database)
        _store = StepResourceStore(url)
    return _store


async def reset_step_resource_store() -> None:
    """Tests and shutdown: drop the cached store."""
    global _store
    if _store is not None:
        await _store.close()
    _store = None
