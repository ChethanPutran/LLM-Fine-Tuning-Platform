"""Request and response models of the models routes (contracts from docs/design/d21)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from pydantic import Field

from backend.api.schemas.base import Contract
from backend.api.schemas.common import ModelVersionSummary
from backend.api.schemas.evaluation import ConfusionMatrix


class ModelVersionCreate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"model_uri": "/app/var/models/optimization/11", "stage": "staging"}
    model_uri: str = Field(description="artifact uri from GET /pipelines/artifacts")
    stage: Literal["staging", "production", "archived"] | None = Field(None)
    description: str | None = Field(None)


class LineageChip(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"label": "Optimize int8", "kind": "step", "uri": None, "current": False}
    label: str
    kind: Literal["data", "step", "graph", "model", "deployment"]
    uri: str | None = Field(None, description="artifact uri, for a link to Artifacts or Lineage")
    current: bool = Field(False, description="true for this version itself")


class ModelVersionDetail(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "summary": {
            "model_id": "m_retina",
            "name": "retina-classifier",
            "version": 3,
            "description": "int8",
            "size_bytes": 1992294,
            "created_at": "2026-12-17T16:20:00Z",
            "stage": "production",
            "source": {
                "execution_id": "5b1e0c9a-3f1e-4c55-9a51-0f6c2a1d7e11",
                "run_number": 11,
                "node_id": "optimize",
                "step_name": "Optimize int8",
            },
            "metrics": {"accuracy": 0.849, "macro_f1": 0.77},
            "metrics_provisional": False,
            "model_uri": "/app/var/models/optimization/11",
        },
        "evaluation_report_id": "e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a",
        "evaluation_split": "test",
        "evaluation_samples": 3513,
        "evaluation_unit": "images",
        "confusion_matrix": {
            "labels": ["No DR", "Mild", "Moderate", "Severe", "Proliferative"],
            "matrix": [
                [2493, 41, 39, 3, 1],
                [92, 98, 52, 2, 0],
                [121, 33, 341, 27, 7],
                [4, 1, 31, 43, 9],
                [3, 0, 16, 9, 43],
            ],
            "short_labels": ["No DR", "Mild", "Moderate", "Severe", "Prolif."],
            "column_labels": ["No DR", "Mild", "Mod.", "Sev.", "Prol."],
        },
        "reproducibility": {
            "code_version": "088b0ae",
            "environment": "Python 3.12.7 · torch 2.6.0 · CPU",
            "data_hash": "sha256:9c41d27a5e0f3b18c6d94e2a7f1b0c85e3d6a9f2b4c7e1d08a5f3b6c9d2e07b",
            "seed": 42,
        },
        "deployments": ["7f3a2c1e-9b44-4d2a-8f0e-2b1d6c3a9e10"],
        "lineage": [
            {"label": "fundus@v3", "kind": "data", "uri": "/app/var/data/datasets/fundus", "current": False},
            {"label": "Preprocess", "kind": "step", "uri": None, "current": False},
            {"label": "retina-cnn rev 6", "kind": "graph", "uri": None, "current": False},
            {"label": "Train · run #11", "kind": "step", "uri": None, "current": False},
            {"label": "Optimize int8", "kind": "step", "uri": None, "current": False},
            {"label": "model v3", "kind": "model", "uri": "/app/var/models/optimization/11", "current": True},
            {"label": "deployment dep-7f3a", "kind": "deployment", "uri": None, "current": False},
        ],
    }
    summary: ModelVersionSummary
    evaluation_report_id: str | None = Field(None, description="id for GET /evaluation/reports/{report_id}")
    evaluation_split: str | None = Field(None, description="e.g. 'test'")
    evaluation_samples: int | None = Field(None)
    evaluation_unit: str | None = Field(None, description="what a sample is, plural: 'images', 'rows', 'documents'")
    confusion_matrix: ConfusionMatrix | None = Field(None)
    reproducibility: ReproducibilityRecord
    deployments: list[str] = Field(description="deployment ids serving this version")
    lineage: list[LineageChip] = Field(
        default_factory=list, description="data, steps and uses of this version in order (from the lineage graph)"
    )


class ModelVersionUpdate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"stage": "production"}
    stage: Literal["staging", "production", "archived"] | None = Field(None)
    description: str | None = Field(None)


class RegisteredModel(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "retina-classifier",
        "task": "image_classification",
        "task_label": "Image classification",
        "description": None,
        "classes": ["No DR", "Mild", "Moderate", "Severe", "Proliferative"],
        "graph_id": "g_8c1d",
        "graph_name": "retina-cnn",
        "metric_labels": {"accuracy": "Accuracy", "macro_f1": "Macro F1"},
        "versions": [
            {
                "model_id": "m_retina",
                "name": "retina-classifier",
                "version": 4,
                "description": None,
                "size_bytes": 7340032,
                "created_at": "2026-12-18T07:10:00Z",
                "stage": "training",
                "source": {
                    "execution_id": "9d2f4c1b-7a3e-4b8c-9e21-3c5d7f1a2b40",
                    "run_number": 12,
                    "node_id": "train",
                    "step_name": "Train",
                },
                "metrics": {"accuracy": 0.866},
                "metrics_provisional": True,
                "model_uri": "/app/var/models/training/12",
            },
            {
                "model_id": "m_retina",
                "name": "retina-classifier",
                "version": 3,
                "description": "int8",
                "size_bytes": 1992294,
                "created_at": "2026-12-17T16:20:00Z",
                "stage": "production",
                "source": {
                    "execution_id": "5b1e0c9a-3f1e-4c55-9a51-0f6c2a1d7e11",
                    "run_number": 11,
                    "node_id": "optimize",
                    "step_name": "Optimize int8",
                },
                "metrics": {"accuracy": 0.849, "macro_f1": 0.77},
                "metrics_provisional": False,
                "model_uri": "/app/var/models/optimization/11",
            },
            {
                "model_id": "m_retina",
                "name": "retina-classifier",
                "version": 2,
                "description": None,
                "size_bytes": 2202009,
                "created_at": "2026-12-15T11:05:00Z",
                "stage": "staging",
                "source": {
                    "execution_id": "2c7a9e3d-1b5f-4d60-8a7e-9f3b1c2d4e55",
                    "run_number": 9,
                    "node_id": "train",
                    "step_name": "Train",
                },
                "metrics": {"accuracy": 0.812, "macro_f1": 0.731},
                "metrics_provisional": False,
                "model_uri": "/app/var/models/training/9",
            },
            {
                "model_id": "m_retina",
                "name": "retina-classifier",
                "version": 1,
                "description": "baseline",
                "size_bytes": 419430,
                "created_at": "2026-12-11T09:00:00Z",
                "stage": "archived",
                "source": {
                    "execution_id": "7e4b2a1c-9d3f-4e5a-b6c7-0a1b2c3d4e66",
                    "run_number": 7,
                    "node_id": "train",
                    "step_name": "Train",
                },
                "metrics": {"accuracy": 0.644, "macro_f1": 0.402},
                "metrics_provisional": False,
                "model_uri": "/app/var/models/training/7",
            },
        ],
        "created_at": "2026-12-11T09:00:00Z",
        "updated_at": "2026-12-18T08:40:00Z",
    }
    name: str
    task: str
    task_label: str = Field(description="display name of the task")
    description: str | None = Field(None)
    classes: list[str] | None = Field(None, description="for classifiers")
    graph_id: str | None = Field(None, description="Model Studio graph id when built from a graph")
    graph_name: str | None = Field(None)
    metric_labels: dict[str, str] = Field(
        default_factory=dict, description="display name of each metric key used in versions[].metrics"
    )
    versions: list[ModelVersionSummary] = Field(description="newest first")
    created_at: datetime
    updated_at: datetime


class RegisteredModelCreate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "retina-classifier",
        "task": "image_classification",
        "description": "Grades diabetic retinopathy",
        "model_uri": "/app/var/models/training/7",
    }
    name: str = Field(description="lowercase kebab-case, 1-64 chars")
    task: str = Field(description="one of RegisteredModelSummary.task")
    description: str | None = Field(None)
    model_uri: str | None = Field(None, description="registers version 1 from this artifact")


class RegisteredModelSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "retina-classifier",
        "task": "image_classification",
        "task_label": "Image classification",
        "version_count": 4,
        "production_version": 3,
        "staging_version": 2,
        "latest_version": 4,
        "updated_at": "2026-12-18T08:40:00Z",
    }
    name: str
    task: Literal[
        "image_classification", "tabular_classification", "regression", "language_model", "time_series", "other"
    ]
    task_label: str = Field(description="display name of the task")
    version_count: int
    production_version: int | None = Field(None)
    staging_version: int | None = Field(None)
    latest_version: int
    updated_at: datetime


class ReproducibilityRecord(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "code_version": "088b0ae",
        "environment": "Python 3.12.7 · torch 2.6.0 · CPU",
        "data_hash": "sha256:9c41d27a5e0f3b18c6d94e2a7f1b0c85e3d6a9f2b4c7e1d08a5f3b6c9d2e07b",
        "seed": 42,
    }
    code_version: str | None = Field(
        None, description="git commit of the platform (short), or its package version when no commit was known"
    )
    environment: str | None = Field(
        None, description="e.g. 'Python 3.12.7 · torch 2.6.0 · CPU' from the producing run; None when not recorded"
    )
    data_hash: str | None = Field(
        None, description="'sha256:<hex>' of the data the training step read (file, or folder of files)"
    )
    seed: int | None = Field(None)


MODELS_EXAMPLE: list[dict[str, Any]] = [
    {
        "name": "retina-classifier",
        "task": "image_classification",
        "task_label": "Image classification",
        "version_count": 4,
        "production_version": 3,
        "staging_version": 2,
        "latest_version": 4,
        "updated_at": "2026-12-18T08:40:00Z",
    },
    {
        "name": "retina-small",
        "task": "image_classification",
        "task_label": "Image classification",
        "version_count": 2,
        "production_version": None,
        "staging_version": 2,
        "latest_version": 2,
        "updated_at": "2026-12-16T10:00:00Z",
    },
    {
        "name": "notes-summariser",
        "task": "language_model",
        "task_label": "Language model",
        "version_count": 1,
        "production_version": None,
        "staging_version": None,
        "latest_version": 1,
        "updated_at": "2026-12-14T15:30:00Z",
    },
    {
        "name": "iop-forecaster",
        "task": "time_series",
        "task_label": "Time series",
        "version_count": 1,
        "production_version": None,
        "staging_version": None,
        "latest_version": 1,
        "updated_at": "2026-12-12T09:15:00Z",
    },
]
