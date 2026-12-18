"""Planned contracts: shared models (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from pydantic import Field

from backend.api.planned.base import Contract


class JobAccepted(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"job_id": "job_8d1e"}
    job_id: str
    execution_id: str | None = Field(None)


class ModelSource(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "execution_id": "5b1e0c9a-3f1e-4c55-9a51-0f6c2a1d7e11",
        "run_number": 11,
        "node_id": "optimize",
        "step_name": "Optimize int8",
    }
    execution_id: str
    run_number: int | None = Field(None, description="project-scoped run number shown as 'Run #11'")
    node_id: str
    step_name: str


class ModelVersionSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "model_id": "m_retina",
        "name": "retina-classifier",
        "version": 3,
        "description": "ResNet-18 fine-tune · int8",
        "size_bytes": 11744051,
    }
    model_id: str | None = Field(None)
    name: str | None = Field(None)
    version: int
    description: str | None = Field(None)
    size_bytes: int | None = Field(None)
    model_name: str | None = Field(None)
    uri: str | None = Field(None)
    created_at: datetime | None = Field(None)
    source_execution_id: str | None = Field(None)
    stage: Literal["training", "staging", "production", "archived"] | None = Field(
        None, description="'training' while the producing run is still running"
    )
    source: ModelSource | None = Field(None, description="run and step that produced the weights")
    model_uri: str | None = Field(
        None,
        description="stored artifact uri (local path or s3://); feeds /pipelines/artifacts/* and /pipelines/lineage",
    )
    metrics: dict[str, float] | None = Field(
        None, description="headline metrics from the latest evaluation (accuracy, macro_f1, ...); empty if none"
    )
    metrics_provisional: bool | None = Field(
        None, description="true when metrics are live validation values from a running training step"
    )
    optimization: str | None = Field(None, description="e.g. 'int8', 'pruned', 'bf16', 'onnx'; None for unoptimized")


class UserRef(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"id": "u_asha", "name": "Asha"}
    id: str
    name: str
    kind: Literal["user", "service_account", "system"] | None = Field(None, description="who acted")
    initials: str | None = Field(None, description="avatar initials from the full name (e.g. 'AK' for Asha K.)")


JobAccepted.model_rebuild()
ModelSource.model_rebuild()
ModelVersionSummary.model_rebuild()
UserRef.model_rebuild()
