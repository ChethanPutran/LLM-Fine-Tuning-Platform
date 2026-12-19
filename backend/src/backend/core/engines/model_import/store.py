"""The ``model_import_analyses`` table (Alembic revision 0017): one row per analysis, kept until ``expires_at``.

``result`` holds the ImportAnalysis fields the API returns plus what the import needs (the MGIR package, the weight
bindings and where the weights are), so an import does not rebuild the model.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, String, delete
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from backend.core.engines.model_import.config import MODEL_IMPORT
from backend.core.engines.model_import.errors import AnalysisNotFoundError
from backend.core.platform.sql_store import SqlStore, aware, default_url

logger = logging.getLogger(__name__)

ID_PREFIX = "ia_"


class _Base(DeclarativeBase):
    pass


class ImportAnalysisRow(_Base):
    __tablename__ = "model_import_analyses"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), index=True)
    source: Mapped[str] = mapped_column(String(32))
    model_ref: Mapped[str] = mapped_column(String(255))
    trust_remote_code: Mapped[bool] = mapped_column(Boolean)
    target_graph_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    result: Mapped[dict[str, Any]] = mapped_column(JSON)
    created_by_id: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class ImportAnalysisStore(SqlStore):
    """Analyses per project; expired ones are deleted when a new one is added."""

    async def add(
        self,
        project_id: str,
        source: str,
        model_ref: str,
        trust_remote_code: bool,
        target_graph_id: str | None,
        result: dict[str, Any],
        created_by: str,
    ) -> str:
        """Store an analysis; returns its id."""
        await self.ready()
        now = datetime.now(UTC)
        analysis_id = f"{ID_PREFIX}{uuid.uuid4().hex[:24]}"
        async with self._session() as session, session.begin():
            await session.execute(delete(ImportAnalysisRow).where(ImportAnalysisRow.expires_at < now))
            session.add(
                ImportAnalysisRow(
                    id=analysis_id,
                    project_id=project_id,
                    source=source,
                    model_ref=model_ref[:255],
                    trust_remote_code=trust_remote_code,
                    target_graph_id=target_graph_id,
                    result={**result, "analysis_id": analysis_id},
                    created_by_id=created_by[:255],
                    created_at=now,
                    expires_at=now + timedelta(hours=MODEL_IMPORT.analysis_ttl_hours),
                )
            )
        return analysis_id

    async def get(self, project_id: str, analysis_id: str) -> dict[str, Any]:
        """The analysis row as a dict; raises AnalysisNotFoundError when unknown, of another project or expired."""
        await self.ready()
        async with self._session() as session:
            row = await session.get(ImportAnalysisRow, analysis_id)
        if row is None or row.project_id != project_id or aware(row.expires_at) < datetime.now(UTC):
            raise AnalysisNotFoundError(f"No analysis {analysis_id!r} in this project (analyses expire after a day)")
        return {
            "id": row.id,
            "source": row.source,
            "model_ref": row.model_ref,
            "trust_remote_code": row.trust_remote_code,
            "target_graph_id": row.target_graph_id,
            "result": row.result,
            "created_by_id": row.created_by_id,
        }


_store: ImportAnalysisStore | None = None


def get_import_analysis_store() -> ImportAnalysisStore:
    """The store for the configured run-store database."""
    global _store
    url = default_url()
    if _store is None or _store.url != url:
        _store = ImportAnalysisStore(url)
    return _store


async def reset_import_analysis_store() -> None:
    """Tests and shutdown: drop the cached store."""
    global _store
    if _store is not None:
        await _store.close()
    _store = None
