"""Data-source tables (D22 §3.2, Alembic revision 0014) and the errors of the data-sources subsystem."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.pipeline_engine.run_store import Base


class DataSourceError(ValueError):
    """A data-source request that cannot be done, explained."""


class DataSourceNotFoundError(DataSourceError):
    """No such provider, hub item or connection."""


class ProviderUnavailableError(DataSourceError):
    """The provider is listed but not implemented (coming soon)."""


class HubUnreachableError(DataSourceError):
    """The hub did not answer (network error, timeout, refused address)."""


class StorageConnectionRow(Base):
    __tablename__ = "storage_connections"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), index=True)
    provider_id: Mapped[str] = mapped_column(String(32))
    uri: Mapped[str] = mapped_column(Text)
    access: Mapped[str] = mapped_column(String(16))
    secret_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_by_id: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DatasetImportRow(Base):
    __tablename__ = "dataset_imports"
    __table_args__ = (Index("ix_dataset_imports_project_provider_ref", "project_id", "provider_id", "ref"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64))
    provider_id: Mapped[str] = mapped_column(String(32))
    ref: Mapped[str] = mapped_column(String(255))
    config: Mapped[str | None] = mapped_column(String(128), nullable=True)
    splits: Mapped[list[str]] = mapped_column(JSON)
    dataset_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    dataset_version: Mapped[str | None] = mapped_column(String(16), nullable=True)
    job_id: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(16))
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
