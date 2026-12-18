"""Planned contracts: ship screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import Contract, Page, planned
from backend.api.planned.common import JobAccepted, ModelVersionSummary, fundus_tile

router = APIRouter()


# Hourly latency of the monitoring example (00:00 to 23:00 of the example day, India time).
LATENCY_P50_EXAMPLE: list[dict[str, Any]] = [
    {"t": "2026-12-17T18:30:00Z", "v": 36},
    {"t": "2026-12-17T19:30:00Z", "v": 35},
    {"t": "2026-12-17T20:30:00Z", "v": 34},
    {"t": "2026-12-17T21:30:00Z", "v": 34},
    {"t": "2026-12-17T22:30:00Z", "v": 35},
    {"t": "2026-12-17T23:30:00Z", "v": 37},
    {"t": "2026-12-18T00:30:00Z", "v": 38},
    {"t": "2026-12-18T01:30:00Z", "v": 39},
    {"t": "2026-12-18T02:30:00Z", "v": 40},
    {"t": "2026-12-18T03:30:00Z", "v": 41},
    {"t": "2026-12-18T04:30:00Z", "v": 40},
    {"t": "2026-12-18T05:30:00Z", "v": 39},
    {"t": "2026-12-18T06:30:00Z", "v": 40},
    {"t": "2026-12-18T07:30:00Z", "v": 41},
    {"t": "2026-12-18T08:30:00Z", "v": 47},
    {"t": "2026-12-18T09:30:00Z", "v": 42},
    {"t": "2026-12-18T10:30:00Z", "v": 40},
    {"t": "2026-12-18T11:30:00Z", "v": 39},
    {"t": "2026-12-18T12:30:00Z", "v": 38},
    {"t": "2026-12-18T13:30:00Z", "v": 37},
    {"t": "2026-12-18T14:30:00Z", "v": 37},
    {"t": "2026-12-18T15:30:00Z", "v": 36},
    {"t": "2026-12-18T16:30:00Z", "v": 36},
    {"t": "2026-12-18T17:30:00Z", "v": 38},
]

LATENCY_P95_EXAMPLE: list[dict[str, Any]] = [
    {"t": "2026-12-17T18:30:00Z", "v": 84},
    {"t": "2026-12-17T19:30:00Z", "v": 82},
    {"t": "2026-12-17T20:30:00Z", "v": 80},
    {"t": "2026-12-17T21:30:00Z", "v": 80},
    {"t": "2026-12-17T22:30:00Z", "v": 83},
    {"t": "2026-12-17T23:30:00Z", "v": 87},
    {"t": "2026-12-18T00:30:00Z", "v": 90},
    {"t": "2026-12-18T01:30:00Z", "v": 92},
    {"t": "2026-12-18T02:30:00Z", "v": 94},
    {"t": "2026-12-18T03:30:00Z", "v": 95},
    {"t": "2026-12-18T04:30:00Z", "v": 92},
    {"t": "2026-12-18T05:30:00Z", "v": 90},
    {"t": "2026-12-18T06:30:00Z", "v": 93},
    {"t": "2026-12-18T07:30:00Z", "v": 96},
    {"t": "2026-12-18T08:30:00Z", "v": 140},
    {"t": "2026-12-18T09:30:00Z", "v": 104},
    {"t": "2026-12-18T10:30:00Z", "v": 95},
    {"t": "2026-12-18T11:30:00Z", "v": 92},
    {"t": "2026-12-18T12:30:00Z", "v": 90},
    {"t": "2026-12-18T13:30:00Z", "v": 88},
    {"t": "2026-12-18T14:30:00Z", "v": 86},
    {"t": "2026-12-18T15:30:00Z", "v": 85},
    {"t": "2026-12-18T16:30:00Z", "v": 84},
    {"t": "2026-12-18T17:30:00Z", "v": 91},
]


# p95 latency per version since the rollout example started (09:40 to 11:00 India time).
ROLLOUT_BASELINE_EXAMPLE: list[dict[str, Any]] = [
    {"t": "2026-12-18T04:10:00Z", "v": 90},
    {"t": "2026-12-18T04:14:13Z", "v": 92},
    {"t": "2026-12-18T04:18:25Z", "v": 88},
    {"t": "2026-12-18T04:22:38Z", "v": 91},
    {"t": "2026-12-18T04:26:51Z", "v": 93},
    {"t": "2026-12-18T04:31:03Z", "v": 89},
    {"t": "2026-12-18T04:35:16Z", "v": 90},
    {"t": "2026-12-18T04:39:28Z", "v": 94},
    {"t": "2026-12-18T04:43:41Z", "v": 92},
    {"t": "2026-12-18T04:47:54Z", "v": 91},
    {"t": "2026-12-18T04:52:06Z", "v": 90},
    {"t": "2026-12-18T04:56:19Z", "v": 89},
    {"t": "2026-12-18T05:00:32Z", "v": 93},
    {"t": "2026-12-18T05:04:44Z", "v": 95},
    {"t": "2026-12-18T05:08:57Z", "v": 91},
    {"t": "2026-12-18T05:13:09Z", "v": 90},
    {"t": "2026-12-18T05:17:22Z", "v": 92},
    {"t": "2026-12-18T05:21:35Z", "v": 91},
    {"t": "2026-12-18T05:25:47Z", "v": 89},
    {"t": "2026-12-18T05:30:00Z", "v": 90},
]

ROLLOUT_CANDIDATE_EXAMPLE: list[dict[str, Any]] = [
    {"t": "2026-12-18T04:10:00Z", "v": 84},
    {"t": "2026-12-18T04:14:13Z", "v": 81},
    {"t": "2026-12-18T04:18:25Z", "v": 79},
    {"t": "2026-12-18T04:22:38Z", "v": 83},
    {"t": "2026-12-18T04:26:51Z", "v": 80},
    {"t": "2026-12-18T04:31:03Z", "v": 78},
    {"t": "2026-12-18T04:35:16Z", "v": 82},
    {"t": "2026-12-18T04:39:28Z", "v": 85},
    {"t": "2026-12-18T04:43:41Z", "v": 79},
    {"t": "2026-12-18T04:47:54Z", "v": 80},
    {"t": "2026-12-18T04:52:06Z", "v": 81},
    {"t": "2026-12-18T04:56:19Z", "v": 77},
    {"t": "2026-12-18T05:00:32Z", "v": 80},
    {"t": "2026-12-18T05:04:44Z", "v": 83},
    {"t": "2026-12-18T05:08:57Z", "v": 79},
    {"t": "2026-12-18T05:13:09Z", "v": 78},
    {"t": "2026-12-18T05:17:22Z", "v": 81},
    {"t": "2026-12-18T05:21:35Z", "v": 80},
    {"t": "2026-12-18T05:25:47Z", "v": 79},
    {"t": "2026-12-18T05:30:00Z", "v": 80},
]


class AlertRule(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "rule_id": "r_drift",
        "metric": "drift_psi",
        "feature": None,
        "threshold": 0.2,
        "for_minutes": 10,
        "severity": "warning",
        "enabled": True,
    }
    rule_id: str | None = Field(None, description="None when creating")
    metric: Literal["error_rate", "latency_p95_ms", "drift_psi", "drift_mmd", "replica_restart"]
    feature: str | None = Field(None, description="for drift rules; None = any input")
    threshold: float
    for_minutes: int = Field(description="condition must hold this long")
    severity: Literal["warning", "critical"]
    enabled: bool


class ArtifactCategoryCount(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"category": "model_graph", "label": "Graph packages", "count": 3}
    category: Literal["dataset", "tokenizer", "model", "checkpoint", "predictions", "report", "model_graph", "endpoint"]
    label: str = Field(description="display label from the backend")
    count: int


class ArtifactCategoryCounts(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "total": 31,
        "project_name": "Vision experiments",
        "categories": [
            {"category": "dataset", "label": "Datasets", "count": 6},
            {"category": "model", "label": "Models", "count": 4},
            {"category": "checkpoint", "label": "Checkpoints", "count": 9},
            {"category": "predictions", "label": "Predictions", "count": 3},
            {"category": "report", "label": "Reports", "count": 5},
            {"category": "model_graph", "label": "Graph packages", "count": 3},
            {"category": "endpoint", "label": "Endpoints", "count": 1},
        ],
    }
    total: int
    project_name: str = Field("", description="name of the current project, for the 'N items in <project>' line")
    categories: list[ArtifactCategoryCount] = Field(description="in display order")


class ArtifactEntry(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "uri": "/app/var/models/optimization/11",
        "name": "optimization/11",
        "category": "model",
        "status": "succeeded",
        "tag": "int8",
        "execution_id": "5b1e0c9a-3f1e-4c55-9a51-0f6c2a1d7e11",
        "run_number": 11,
        "created_at": "2026-12-14T16:05:00Z",
    }
    uri: str = Field(description="stored path or URL of the artifact")
    name: str = Field(description="short name: the output folder and its parent, e.g. 'training/12'")
    category: Literal["dataset", "tokenizer", "model", "checkpoint", "predictions", "report", "model_graph", "endpoint"]
    status: Literal["running", "succeeded", "failed", "stopped"] = Field(
        description="state of the step that writes it; 'running' while the step still writes"
    )
    tag: str | None = Field(None, description="short variant note from the backend, e.g. 'int8', 'LoRA'")
    execution_id: str
    run_number: int | None = Field(None)
    created_at: datetime


class ArtifactFile(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"name": "evaluation.json", "size_bytes": 2458, "is_dir": False}
    name: str = Field(description="path relative to the artifact folder")
    size_bytes: int
    is_dir: bool = False


class ArtifactOverview(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "uri": "/app/var/models/optimization/11",
        "name": "optimization/11",
        "category": "model",
        "kind_label": "Model (optimized, int8)",
        "step_label": "Optimize",
        "run_number": 11,
        "execution_id": "5b1e0c9a-3f1e-4c55-9a51-0f6c2a1d7e11",
        "location": "local",
        "object_store_copy": True,
        "used_by": ["Deployment dep-7f3a", "Batch inference run #11"],
        "made_from": ["training/11", "processed/11", "fundus@v3"],
        "files": [
            {"name": "config.json", "size_bytes": 812, "is_dir": False},
            {"name": "evaluation.json", "size_bytes": 2458, "is_dir": False},
            {"name": "model.int8.pt", "size_bytes": 1992294, "is_dir": False},
            {"name": "labels.txt", "size_bytes": 41, "is_dir": False},
            {"name": "model.onnx", "size_bytes": 3984588, "is_dir": False},
            {"name": "card.md", "size_bytes": 3310, "is_dir": False},
        ],
    }
    uri: str
    name: str
    category: Literal["dataset", "tokenizer", "model", "checkpoint", "predictions", "report", "model_graph", "endpoint"]
    kind_label: str = Field(description="display kind from the backend, e.g. 'Model (optimized, int8)'")
    step_label: str = Field(description="label of the stage that produced it, e.g. 'Optimize'")
    run_number: int | None = Field(None)
    execution_id: str
    location: Literal["local", "s3", "url"]
    object_store_copy: bool = Field(False, description="a copy is also in the object store (d16)")
    used_by: list[str] = Field(description="display labels of what consumes it (deployments, runs), from lineage")
    made_from: list[str] = Field(description="short names of its inputs, nearest first, from lineage")
    files: list[ArtifactFile] = Field(description="files of a folder artifact (top level); empty for a single file")


class ArtifactFilePreview(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "evaluation.json",
        "size_bytes": 2458,
        "format": "json",
        "content": (
            '{\n  "accuracy": 0.849,\n  "macro_f1": 0.770,\n  "per_class": {\n    "No DR": 0.965, "Mild": 0.402,\n'
            '    "Moderate": 0.644, …\n  },\n  "samples": 3513\n}'
        ),
        "truncated": True,
    }
    name: str
    size_bytes: int
    format: Literal["json", "text", "image", "binary"]
    content: str | None = Field(None, description="the start of a text file, abridged by the backend; None for binary")
    truncated: bool = Field(False, description="content is shortened")


class BatchClassCount(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"label": "Proliferative", "short_label": "Prolif.", "count": 85}
    label: str
    short_label: str | None = Field(None, description="abbreviated class name for chart axes, e.g. 'Prolif.'")
    count: int


class BatchInferenceSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "job_id": "0412c3d4-5e6f-4a1b-8c9d-0e1f2a3b4c5d",
        "name": "batch-0412",
        "status": "running",
        "model_uri": "/app/var/models/optimization/11",
        "model_name": "retina-classifier",
        "model_version": 3,
        "dataset_uri": "/app/var/data/uploads/fundus-2025-unlabelled",
        "dataset_name": "fundus-2025-unlabelled",
        "batch_size": 64,
        "runtime_label": "CPU, int8",
        "unit": "images",
        "processed": 2122,
        "total": 3120,
        "progress": 68,
        "rows_per_second": 41,
        "eta_seconds": 25,
        "failed_inputs": 3,
        "failed_reason": "unreadable files, skipped",
        "class_counts": [
            {"label": "No DR", "short_label": None, "count": 1084},
            {"label": "Mild", "short_label": None, "count": 297},
            {"label": "Moderate", "short_label": None, "count": 501},
            {"label": "Severe", "short_label": None, "count": 152},
            {"label": "Proliferative", "short_label": "Prolif.", "count": 85},
        ],
        "low_confidence_threshold": 0.6,
        "low_confidence_rows": 214,
        "predictions_uri": "/app/var/data/predictions/0412/predictions.jsonl",
        "error": None,
        "created_at": "2026-12-18T10:20:00Z",
    }
    job_id: str
    name: str = Field(description="short job name, e.g. 'batch-0412'")
    status: Literal["pending", "running", "paused", "completed", "failed", "cancelled", "interrupted"]
    model_uri: str
    model_name: str | None = Field(None)
    model_version: int | None = Field(None)
    dataset_uri: str
    dataset_name: str
    batch_size: int
    runtime_label: str | None = Field(None, description="e.g. 'CPU, int8'")
    unit: Literal["images", "rows", "prompts"]
    processed: int
    total: int
    progress: float = Field(description="0..100")
    rows_per_second: float | None = Field(None)
    eta_seconds: float | None = Field(None)
    failed_inputs: int
    failed_reason: str | None = Field(None, description="e.g. 'unreadable files, skipped'")
    class_counts: list[BatchClassCount] = Field(
        description="predictions per class in class order; empty for regression and LMs"
    )
    low_confidence_threshold: float | None = Field(None)
    low_confidence_rows: int
    predictions_uri: str | None = Field(None)
    error: str | None = Field(None)
    created_at: datetime


class BatchPrediction(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "key": "img_00003.jpg",
        "predicted": "Mild",
        "confidence": 0.54,
        "top_k": [{"Mild": 0.54}, {"No DR": 0.31}],
        "completion": None,
    }
    key: str = Field(description="file name or row index")
    predicted: str | float | None = Field(None, description="top class or value; None for LMs")
    confidence: float | None = Field(None)
    top_k: list[dict[str, float]] | None = Field(None)
    completion: str | None = Field(None, description="language models")


class BatchJobListItem(Contract):
    """A row of the batch jobs list pane."""

    EXAMPLE: ClassVar[dict[str, Any]] = {
        "job_id": "0412c3d4-5e6f-4a1b-8c9d-0e1f2a3b4c5d",
        "name": "batch-0412",
        "dataset_name": "fundus-2025-unlabelled",
        "status": "running",
        "progress": 68,
        "rows_written": 2119,
        "error_summary": None,
        "created_at": "2026-12-18T10:20:00Z",
    }
    job_id: str
    name: str = Field(description="short job name, e.g. 'batch-0412'")
    dataset_name: str
    status: Literal["pending", "running", "paused", "completed", "failed", "cancelled", "interrupted"]
    progress: float = Field(description="0..100")
    rows_written: int = Field(description="rows in predictions.jsonl so far ('Completed · 1,204 rows')")
    error_summary: str | None = Field(None, description="short reason of a failed job, e.g. 'model not found'")
    created_at: datetime


BATCH_JOBS_EXAMPLE: dict[str, Any] = {
    "items": [
        BatchJobListItem.EXAMPLE,
        {
            "job_id": "0398a1b2-3c4d-4e5f-9a6b-7c8d9e0f1a2b",
            "name": "batch-0398",
            "dataset_name": "clinic-b-march",
            "status": "completed",
            "progress": 100,
            "rows_written": 1204,
            "error_summary": None,
            "created_at": "2026-12-17T15:02:00Z",
        },
        {
            "job_id": "0371f0e1-d2c3-4b4a-8596-a7b8c9d0e1f2",
            "name": "batch-0371",
            "dataset_name": "fundus-2024-holdout",
            "status": "completed",
            "progress": 100,
            "rows_written": 828,
            "error_summary": None,
            "created_at": "2026-12-15T09:30:00Z",
        },
        {
            "job_id": "0355e4d3-c2b1-4a09-8f7e-6d5c4b3a2918",
            "name": "batch-0355",
            "dataset_name": "clinic-b-feb",
            "status": "failed",
            "progress": 0,
            "rows_written": 0,
            "error_summary": "model not found",
            "created_at": "2026-12-12T11:45:00Z",
        },
    ],
    "next_cursor": None,
}

BATCH_PREDICTIONS_EXAMPLE: dict[str, Any] = {
    "items": [
        {"key": f"img_0000{i + 1}.jpg", "predicted": p, "confidence": c, "top_k": None, "completion": None}
        for i, (p, c) in enumerate(
            [
                ("No DR", 0.97),
                ("Moderate", 0.81),
                ("Mild", 0.54),
                ("No DR", 0.92),
                ("Severe", 0.68),
                ("Moderate", 0.77),
                ("Proliferative", 0.58),
            ]
        )
    ],
    "next_cursor": "7",
}


class ClassShare(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"label": "Moderate", "reference": 0.23, "current": 0.31}
    label: str
    short_label: str | None = Field(None, description="abbreviated class name for chart axes, e.g. 'Prolif.'")
    reference: float = Field(description="share in training data, 0..1")
    current: float = Field(description="share in the window, 0..1")


class ConfusionMatrix(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "labels": ["No DR", "Mild", "Moderate", "Severe", "Proliferative"],
        "matrix": [[402, 12, 4, 0, 0], [9, 88, 11, 1, 0], [3, 10, 171, 7, 1], [0, 1, 9, 52, 4], [0, 0, 2, 9, 33]],
    }
    labels: list[str] = Field(description="class names, row/column order")
    matrix: list[list[int]] = Field(description="rows: true class, columns: predicted")
    short_labels: list[str] | None = Field(
        None, description="abbreviated class names for narrow matrix headers (e.g. 'Prolif.'), same order as labels"
    )
    column_labels: list[str] | None = Field(
        None, description="still shorter names for the column headers when the columns are narrow (e.g. 'Mod.')"
    )


class DeploymentAlert(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "alert_id": "al_91c2",
        "severity": "warning",
        "status": "resolved",
        "message": "p95 latency spike to 140 ms",
        "rule_id": "r_latency",
        "started_at": "2026-12-18T14:12:00Z",
        "resolved_at": "2026-12-18T14:21:00Z",
    }
    alert_id: str
    severity: Literal["warning", "critical", "info"]
    status: Literal["open", "resolved"]
    message: str
    rule_id: str | None = Field(None)
    started_at: datetime
    resolved_at: datetime | None = Field(None)


class DeploymentDetail(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "summary": {
            "deployment_id": "7f3a2c1e-9b44-4d2a-8f0e-2b1d6c3a9e10",
            "model_name": "retina-classifier",
            "model_version": 3,
            "model_uri": "/app/var/models/optimization/11",
            "target": "docker",
            "target_short_label": "Docker",
            "status": "healthy",
            "replicas_ready": 2,
            "replicas_desired": 2,
            "endpoint": "http://localhost:49213",
            "started_at": "2026-12-17T07:12:00Z",
            "uptime_seconds": 97200,
            "active_rollout_id": None,
        },
        "target_label": "Docker on this machine",
        "runtime_label": "CPU, int8",
        "routes": ["POST /predict"],
        "api_key_required": True,
        "health": {
            "status": "ok",
            "checked_at": "2026-12-18T10:31:48Z",
            "age_ms": 12,
            "response_ms": 4.2,
            "path": "/health",
        },
        "traffic_24h": {
            "window": "24h",
            "requests": 4812,
            "error_rate": 0.002,
            "latency_p50_ms": 38,
            "latency_p95_ms": 91,
            "peak_per_minute": 6.1,
        },
        "usage": {"curl": 'curl -H "X-API-Key: $KEY" -F image=@eye.jpg \\\n  http://localhost:49213/predict'},
        "input_kind": "image_folder",
        "candidate_version": 4,
        "last_try": {
            "status_code": 200,
            "elapsed_ms": 41,
            "body": (
                '{\n  "prediction": "Moderate",\n  "probabilities": {\n    "No DR": 0.06, "Mild": 0.11,\n'
                '    "Moderate": 0.71, "Severe": 0.09,\n    "Proliferative": 0.03\n  }\n}'
            ),
        },
    }
    summary: DeploymentSummary
    target_label: str = Field(description="e.g. 'Docker on this machine'")
    runtime_label: str | None = Field(None, description="e.g. 'CPU, int8'")
    routes: list[str] = Field(description="e.g. ['POST /predict']")
    api_key_required: bool
    health: DeploymentHealth
    traffic_24h: DeploymentTraffic
    usage: dict[str, str] = Field(description="snippets keyed by language ('curl','python'), from serving.usage")
    input_kind: Literal["image_folder", "tabular", "text"] = Field(description="drives the Try-it input (file vs JSON)")
    candidate_version: int | None = Field(
        None, description="newest registered version newer than the deployed one ('Roll out v4...'); None when none"
    )
    last_try: DeploymentTryResponse | None = Field(
        None, description="the last 'Try it' response on this deployment, kept by the server so the pane is not empty"
    )


class DeploymentHealth(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "status": "ok",
        "checked_at": "2026-12-18T10:31:48Z",
        "response_ms": 4.2,
        "path": "/health",
    }
    status: Literal["ok", "failing", "unknown"]
    checked_at: datetime
    age_ms: int | None = Field(None, description="milliseconds since the last check when the API answered")
    response_ms: float | None = Field(None)
    path: str = Field(description="'/health'")


class DeploymentMonitoring(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "window": "24h",
        "tiles": [
            {
                "key": "requests",
                "label": "Requests",
                "value": 4812,
                "display": "4,812",
                "detail": "peak 6.1 per minute",
                "status": None,
            },
            {
                "key": "error_rate",
                "label": "Error rate",
                "value": 0.002,
                "display": "0.2%",
                "detail": "under 1%",
                "status": "good",
            },
            {
                "key": "latency_p95",
                "label": "Latency p95",
                "value": 91,
                "display": "91 ms",
                "detail": "under 200 ms",
                "status": "good",
            },
            {
                "key": "inputs_drifting",
                "label": "Inputs drifting",
                "value": 1,
                "display": "1 of 4",
                "detail": None,
                "status": "warning",
            },
        ],
        "latency_p50": LATENCY_P50_EXAMPLE,
        "latency_p95": LATENCY_P95_EXAMPLE,
        "classes": [
            {"label": "No DR", "reference": 0.5, "current": 0.44},
            {"label": "Mild", "reference": 0.13, "current": 0.12},
            {"label": "Moderate", "reference": 0.23, "current": 0.31},
            {"label": "Severe", "reference": 0.08, "current": 0.08},
            {"label": "Proliferative", "short_label": "Prolif.", "reference": 0.06, "current": 0.05},
        ],
        "drift": [
            {
                "input": "brightness",
                "measure": "psi",
                "score": 0.24,
                "status": "warning",
                "since": "2026-12-18T03:30:00Z",
            },
            {"input": "contrast", "measure": "psi", "score": 0.08, "status": "good", "since": None},
            {"input": "image size", "measure": "psi", "score": 0.02, "status": "good", "since": None},
            {"input": "embedding (512-d)", "measure": "mmd", "score": 0.031, "status": "good", "since": None},
        ],
        "banner": (
            'input drift on "brightness" (PSI 0.24) since 09:00. Images from the new Canon camera look darker than'
            " the training data."
        ),
        "banner_severity": "warning",
        "banner_link": {
            "label": "Check the Canon slice",
            "evaluation_report_id": "e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a",
            "slice": "Camera: Canon",
        },
    }
    window: str
    tiles: list[MonitoringTile]
    latency_p50: list[TimePoint]
    latency_p95: list[TimePoint]
    classes: list[ClassShare] = Field(description="empty for regression and LMs")
    drift: list[DriftRow]
    banner: str | None = Field(None, description="backend-written summary of the worst open alert")
    banner_severity: Literal["warning", "critical", "info"] | None = Field(None, description="severity of that alert")
    banner_link: MonitoringBannerLink | None = Field(None, description="where to look next, e.g. the slice it hits")


class MonitoringBannerLink(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "label": "Check the Canon slice",
        "evaluation_report_id": "e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a",
        "slice": "Camera: Canon",
    }
    label: str = Field(description="link text written by the backend")
    evaluation_report_id: str = Field(description="evaluation report to open")
    slice: str | None = Field(None, description="slice of that report the alert concerns")


class DeploymentSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "deployment_id": "7f3a2c1e-9b44-4d2a-8f0e-2b1d6c3a9e10",
        "model_name": "retina-classifier",
        "model_version": 3,
        "model_uri": "/app/var/models/optimization/11",
        "target": "docker",
        "target_short_label": "Docker",
        "status": "healthy",
        "replicas_ready": 2,
        "replicas_desired": 2,
        "endpoint": "http://localhost:49213",
        "started_at": "2026-12-17T07:12:00Z",
        "uptime_seconds": 97200,
        "active_rollout_id": None,
    }
    deployment_id: str = Field(
        description="id of the deployment step (= deployment job id), shown shortened as dep-7f3a"
    )
    model_name: str | None = Field(None, description="registry name, None when the deployed model is not registered")
    model_version: int | None = Field(None)
    model_uri: str
    target: Literal["docker", "kubernetes"] = Field(description="implemented targets only")
    target_short_label: str | None = Field(
        None, description="list label of the target, e.g. 'Docker', 'Kubernetes manifest'"
    )
    status: Literal["healthy", "degraded", "starting", "stopped", "failed"]
    replicas_ready: int
    replicas_desired: int
    endpoint: str | None = Field(None, description="e.g. http://localhost:49213")
    started_at: datetime | None = Field(None, description="for 'up 1 day 3 h'")
    uptime_seconds: int | None = Field(
        None, description="seconds since started_at, computed by the server (the subtitle's 'up 1 day 3 h')"
    )
    active_rollout_id: str | None = Field(None)


class DeploymentTraffic(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "window": "24h",
        "requests": 4812,
        "error_rate": 0.002,
        "latency_p50_ms": 38,
        "latency_p95_ms": 91,
        "peak_per_minute": 6.1,
    }
    window: Literal["1h", "24h", "7d", "30d"]
    requests: int
    error_rate: float = Field(description="0..1")
    latency_p50_ms: float | None = Field(None)
    latency_p95_ms: float | None = Field(None)
    peak_per_minute: float | None = Field(None)


class DeploymentTryRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"route": "/predict", "body": {"images": ["/9j/4AAQSkZJRgABAQ..."], "top_k": 5}}
    route: str | None = Field(None, description="e.g. '/predict'")
    body: dict[str, Any] = Field(description="forwarded as JSON; images as base64 strings in 'images'")


class DeploymentTryResponse(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "status_code": 200,
        "elapsed_ms": 41,
        "body": {
            "predictions": [
                {
                    "label": "Moderate",
                    "probabilities": {
                        "No DR": 0.06,
                        "Mild": 0.11,
                        "Moderate": 0.71,
                        "Severe": 0.09,
                        "Proliferative": 0.03,
                    },
                }
            ]
        },
    }
    status_code: int
    elapsed_ms: float
    body: dict[str, Any] | str = Field(description="model server response")


class DriftRow(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "input": "brightness",
        "measure": "psi",
        "score": 0.24,
        "status": "warning",
        "since": "2026-12-18T09:00:00Z",
    }
    input: str = Field(description="feature name, e.g. 'brightness', 'embedding (512-d)'")
    measure: Literal["psi", "mmd", "ks"]
    score: float
    status: Literal["good", "warning", "critical"]
    since: datetime | None = Field(None, description="when it crossed the threshold")


class EvaluationMetricTile(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "key": "calibration_error",
        "label": "Calibration error",
        "value": 0.041,
        "unit": None,
        "context": None,
        "delta": -0.008,
        "higher_is_better": False,
    }
    key: str = Field(description="accuracy | macro_f1 | quadratic_kappa | calibration_error | latency_ms | ...")
    label: str = Field(description="display label from the backend")
    value: float
    unit: str | None = Field(None, description="e.g. 'ms'")
    context: str | None = Field(None, description="e.g. 'int8 CPU'")
    delta: float | None = Field(None, description="value minus baseline")
    higher_is_better: bool
    decimals: int = Field(3, description="decimals shown for the value and its delta (backend chooses per metric)")


# The Evaluation design's mistake thumbnails: a fundus with the optic disc a little further right in each.
def _mistake_thumb(index: int) -> str:
    return fundus_tile(92, 70, 0.45 + index * 0.05, [("#F2D3A8", 0, 11), ("#B5735A", 12, 60), ("#1D1D1F", 61, 100)])


class EvaluationMistake(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "sample_id": "412",
        "file": "proliferative/img_0412.jpg",
        "true_class": "Proliferative",
        "predicted_class": "Severe",
        "confidence": 0.62,
        "image_url": "/api/v1/evaluation/reports/e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a/samples/412/image",
    }
    sample_id: str
    file: str | None = Field(None, description="relative path within the dataset")
    true_class: str
    predicted_class: str
    confidence: float = Field(description="probability of the predicted class")
    image_url: str | None = Field(
        None, description="path of the thumbnail endpoint, or an inline data: URL (the contract preview's examples)"
    )


class EvaluationReport(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "summary": {
            "report_id": "e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a",
            "model_uri": "/app/var/models/optimization/11",
            "model_name": "retina-classifier",
            "model_version": 3,
            "dataset_uri": "/app/var/data/processed/11",
            "dataset_name": "fundus-2025-clean",
            "split": "test",
            "samples": 828,
            "sample_unit": "images",
            "task": "classification",
            "headline": {"accuracy": 0.903, "macro_f1": 0.844},
            "execution_id": "5b1e0c9a-3f1e-4c55-9a51-0f6c2a1d7e11",
            "run_number": 11,
            "created_at": "2026-12-14T16:20:00Z",
        },
        "baseline": {
            "report_id": "a91d0c4e-2b7f-4e13-9c5d-3e8f1a2b6c70",
            "model_uri": "/app/var/models/training/9",
            "model_name": "retina-classifier",
            "model_version": 2,
            "dataset_uri": "/app/var/data/processed/11",
            "dataset_name": "fundus-2025-clean",
            "split": "test",
            "samples": 828,
            "sample_unit": "images",
            "task": "classification",
            "headline": {"accuracy": 0.882, "macro_f1": 0.81},
            "execution_id": "2c4d6e8f-1a3b-4c5d-8e9f-0a1b2c3d4e5f",
            "run_number": 9,
            "created_at": "2026-12-10T11:05:00Z",
        },
        "tiles": [
            {"key": "accuracy", "label": "Accuracy", "value": 0.903, "delta": 0.021, "higher_is_better": True},
            {"key": "macro_f1", "label": "Macro F1", "value": 0.844, "delta": 0.034, "higher_is_better": True},
            {
                "key": "quadratic_kappa",
                "label": "Quadratic kappa",
                "value": 0.91,
                "delta": 0.02,
                "higher_is_better": True,
                "decimals": 2,
            },
            {
                "key": "calibration_error",
                "label": "Calibration error",
                "value": 0.041,
                "unit": None,
                "context": None,
                "delta": -0.008,
                "higher_is_better": False,
            },
            {
                "key": "latency_ms",
                "label": "Latency",
                "value": 38,
                "unit": "ms",
                "context": "int8 CPU",
                "delta": 3,
                "higher_is_better": False,
                "decimals": 0,
            },
        ],
        "per_class": [
            {"name": "No DR", "support": 418, "precision": 0.97, "recall": 0.96, "f1": 0.97},
            {"name": "Mild", "support": 109, "precision": 0.79, "recall": 0.81, "f1": 0.8},
            {"name": "Moderate", "support": 192, "precision": 0.87, "recall": 0.89, "f1": 0.88},
            {"name": "Severe", "support": 66, "precision": 0.75, "recall": 0.79, "f1": 0.77},
            {"name": "Proliferative", "support": 44, "precision": 0.87, "recall": 0.75, "f1": 0.8},
        ],
        "insights": ["Lowest recall: Proliferative, mostly predicted as Severe."],
        "confusion_matrix": {
            "labels": ["No DR", "Mild", "Moderate", "Severe", "Proliferative"],
            "matrix": [[402, 12, 4, 0, 0], [9, 88, 11, 1, 0], [3, 10, 171, 7, 1], [0, 1, 9, 52, 4], [0, 0, 2, 9, 33]],
            "short_labels": ["No DR", "Mild", "Moderate", "Severe", "Prolif."],
        },
        "slices": [
            {
                "name": "Camera: Topcon",
                "samples": 512,
                "metrics": {"accuracy": 0.921, "macro_f1": 0.861},
                "delta_vs_overall": {"accuracy": 0.018, "macro_f1": 0.017},
                "status": "meets_target",
            },
            {
                "name": "Camera: Canon",
                "samples": 316,
                "metrics": {"accuracy": 0.873, "macro_f1": 0.809},
                "delta_vs_overall": {"accuracy": -0.03, "macro_f1": -0.035},
                "status": "below_target",
            },
            {
                "name": "Image quality: low",
                "samples": 97,
                "metrics": {"accuracy": 0.804, "macro_f1": 0.742},
                "delta_vs_overall": {"accuracy": -0.099, "macro_f1": -0.102},
                "status": "below_target",
            },
            {
                "name": "Age 60+",
                "samples": 241,
                "metrics": {"accuracy": 0.896, "macro_f1": 0.835},
                "delta_vs_overall": {"accuracy": -0.007, "macro_f1": -0.009},
                "status": "meets_target",
            },
        ],
        "mistakes_preview": [
            {
                "sample_id": "412",
                "file": "proliferative/img_0412.jpg",
                "true_class": "Proliferative",
                "predicted_class": "Severe",
                "confidence": 0.62,
                "image_url": _mistake_thumb(0),
            },
            {
                "sample_id": "88",
                "file": "mild/img_0088.jpg",
                "true_class": "Mild",
                "predicted_class": "No DR",
                "confidence": 0.71,
                "image_url": _mistake_thumb(1),
            },
            {
                "sample_id": "301",
                "file": "severe/img_0301.jpg",
                "true_class": "Severe",
                "predicted_class": "Moderate",
                "confidence": 0.55,
                "image_url": _mistake_thumb(2),
            },
            {
                "sample_id": "157",
                "file": "moderate/img_0157.jpg",
                "true_class": "Moderate",
                "predicted_class": "Mild",
                "confidence": 0.58,
                "image_url": _mistake_thumb(3),
            },
        ],
        "mistakes_total": 80,
        "leakage_check": {"status": "passed", "method": "perceptual hash, Hamming distance <= 4", "duplicates": 0},
        "report_uri": "/app/var/data/reports/e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a.json",
    }
    summary: EvaluationReportSummary
    baseline: EvaluationReportSummary | None = Field(None, description="set when compare_to was given")
    tiles: list[EvaluationMetricTile]
    per_class: list[PerClassMetrics] = Field(description="classifiers only")
    insights: list[str] = Field(
        description="backend-written notes, e.g. 'Lowest recall: Proliferative, mostly predicted as Severe.'"
    )
    confusion_matrix: ConfusionMatrix | None = Field(None)
    slices: list[EvaluationSlice]
    mistakes_preview: list[EvaluationMistake] = Field(description="first 4")
    mistakes_total: int
    leakage_check: LeakageCheck
    report_uri: str = Field(description="stored JSON path (for Artifacts)")


class EvaluationReportSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "report_id": "e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a",
        "model_uri": "/app/var/models/optimization/11",
        "model_name": "retina-classifier",
        "model_version": 3,
        "dataset_uri": "/app/var/data/processed/11",
        "dataset_name": "fundus-2025-clean",
        "split": "test",
        "samples": 828,
        "task": "classification",
        "headline": {"accuracy": 0.903, "macro_f1": 0.844},
        "execution_id": "5b1e0c9a-3f1e-4c55-9a51-0f6c2a1d7e11",
        "run_number": 11,
        "created_at": "2026-12-14T16:20:00Z",
    }
    report_id: str = Field(description="evaluation job id")
    model_uri: str
    model_name: str | None = Field(None)
    model_version: int | None = Field(None)
    dataset_uri: str
    dataset_name: str
    split: Literal["test", "validation", "all"]
    samples: int
    sample_unit: str | None = Field(None, description="what a sample is, plural: 'images', 'rows', 'documents'")
    task: Literal["classification", "regression", "language_model"]
    headline: dict[str, float] = Field(description="accuracy/macro_f1 or rmse/r2 or perplexity")
    execution_id: str
    run_number: int | None = Field(None)
    created_at: datetime


class EvaluationSlice(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "Camera: Canon",
        "samples": 316,
        "metrics": {"accuracy": 0.873, "macro_f1": 0.809},
        "delta_vs_overall": {"accuracy": -0.03, "macro_f1": -0.035},
        "status": "below_target",
    }
    name: str = Field(description="e.g. 'Camera: Canon'")
    samples: int
    metrics: dict[str, float] = Field(description="accuracy, macro_f1, ...")
    delta_vs_overall: dict[str, float] = Field(description="same keys, slice minus overall")
    status: Literal["meets_target", "below_target"] | None = Field(None, description="None when no target is set")


class ExportCheck(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "supported": True,
        "message": "every layer in this graph has an ONNX lowering.",
        "estimated_size_bytes": 46871347,
        "unsupported_components": [],
    }
    supported: bool
    message: str = Field(description="continues 'Supported: ' or 'Not supported: '")
    estimated_size_bytes: int | None = Field(None)
    unsupported_components: list[str] = Field(description="node ids without a lowering")


class ExportFormat(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "onnx",
        "label": "ONNX",
        "status": "supported",
        "reason": None,
        "fields": [
            {
                "name": "opset",
                "type": "select",
                "default": 17,
                "options": [{"value": 17, "label": "17"}, {"value": 18, "label": "18"}],
            }
        ],
        "check": {
            "supported": True,
            "message": "every layer in this graph has an ONNX lowering.",
            "estimated_size_bytes": 46871347,
            "unsupported_components": [],
        },
    }
    id: Literal["onnx", "torchscript", "torch_export", "int8_state_dict", "huggingface", "tensorrt", "coreml", "edge"]
    label: str
    status: Literal["supported", "not_applicable", "coming_soon", "unsupported"]
    reason: str | None = Field(None, description="e.g. 'Not applicable to graph models'")
    fields_: Any = Field(
        description=(
            "option schema in the same shape as the stage catalog fields, plus 'group' (a heading shared by several"
            " fields), 'depends_on' (a boolean field that enables this one) and 'display' ('segmented' for a select,"
            " 'scientific' for a number such as 1e-4)"
        ),
        alias="fields",
    )
    check: ExportCheck | None = Field(None, description="only for supported formats")
    default_artifact_name: str | None = Field(
        None, description="name the export is saved under in Artifacts, e.g. 'retina-classifier-v3.onnx'"
    )


ONNX_EXPORT_FIELDS: list[dict[str, Any]] = [
    {
        "name": "opset",
        "label": "Opset",
        "type": "select",
        "default": 17,
        "options": [{"value": 17, "label": "17"}, {"value": 18, "label": "18"}],
    },
    {
        "name": "dynamic_batch",
        "label": "Batch dimension (B)",
        "group": "Dynamic axes",
        "type": "boolean",
        "default": True,
    },
    {
        "name": "dynamic_image_size",
        "label": "Image size (H, W)",
        "group": "Dynamic axes",
        "type": "boolean",
        "default": False,
    },
    {
        "name": "verify",
        "label": "Compare outputs with PyTorch on 32 test images",
        "group": "Verify",
        "type": "boolean",
        "default": True,
    },
    {
        "name": "tolerance",
        "label": "Tolerance",
        "group": "Verify",
        "type": "number",
        "default": 0.0001,
        "display": "scientific",
        "depends_on": "verify",
    },
    {
        "name": "precision",
        "label": "Precision",
        "type": "select",
        "display": "segmented",
        "default": "float32",
        "options": [
            {"value": "float32", "label": "float32"},
            {"value": "float16", "label": "float16"},
            {"value": "int8", "label": "int8"},
        ],
    },
]


def _export_format(fid: str, label: str, status: str, reason: str | None = None) -> dict[str, Any]:
    """An example ExportFormat without options (the formats listed under ONNX in the design)."""
    return {"id": fid, "label": label, "status": status, "reason": reason, "fields": [], "check": None}


class ExportFormatCatalog(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "model_kind": "graph",
        "parameters": 11200000,
        "input_spec": "image float32 [B, 3, 224, 224]",
        "formats": [
            {
                "id": "onnx",
                "label": "ONNX",
                "status": "supported",
                "reason": None,
                "fields": ONNX_EXPORT_FIELDS,
                "check": {
                    "supported": True,
                    "message": "every layer in this graph has an ONNX lowering.",
                    "estimated_size_bytes": 46871347,
                    "unsupported_components": [],
                },
                "default_artifact_name": "retina-classifier-v3.onnx",
            },
            _export_format("torchscript", "TorchScript", "supported"),
            _export_format("torch_export", "torch.export", "supported"),
            _export_format("int8_state_dict", "int8 state dict", "supported"),
            _export_format("huggingface", "Hugging Face format", "not_applicable", "Not applicable to graph models"),
            _export_format("tensorrt", "TensorRT", "coming_soon"),
            _export_format("coreml", "Core ML", "coming_soon"),
            _export_format("edge", "Edge targets", "coming_soon"),
        ],
        "default_format": "onnx",
    }
    model_kind: Literal["graph", "language_model"]
    parameters: int
    input_spec: str = Field(description="e.g. 'image float32 [B, 3, 224, 224]'")
    formats: list[ExportFormat]
    default_format: str


class ExportRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "format": "onnx",
        "options": {
            "opset": 17,
            "dynamic_batch": True,
            "dynamic_image_size": False,
            "verify": True,
            "verify_samples": 32,
            "tolerance": 0.0001,
            "precision": "float32",
        },
        "artifact_name": "retina-classifier-v3.onnx",
    }
    format: str = Field(description="ExportFormat.id with status 'supported'")
    options: dict[str, Any] = Field(description="values for the format's fields, validated by the backend config model")
    artifact_name: str | None = Field(None, description="default '<model>-v<version>.<ext>'")


class Guardrail(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "metric": "latency_p95_ms",
        "label": "Latency p95",
        "limit": 120,
        "status": "passing",
        "candidate_value": 80,
        "detail": "v4 80 ms vs limit 120 ms",
        "min_samples": None,
    }
    metric: Literal["error_rate", "latency_p95_ms", "accuracy_on_feedback"]
    label: str
    limit: float
    status: Literal["passing", "watching", "failing"]
    candidate_value: float | None = Field(None)
    detail: str = Field(description="e.g. 'v4 80 ms vs limit 120 ms', '38 labelled requests so far; needs 100'")
    min_samples: int | None = Field(None)


class LeakageCheck(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "status": "passed",
        "method": "perceptual hash, Hamming distance <= 4",
        "duplicates": 0,
    }
    status: Literal["passed", "failed", "not_run"]
    method: str = Field(description="e.g. 'perceptual hash, Hamming distance <= 4'")
    duplicates: int = Field(description="test samples near-duplicate to a training sample")


class ModelCard(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "model_name": "retina-classifier",
        "version": 3,
        "stage": "production",
        "owner": "Asha Kumar",
        "updated_by": "Asha Kumar",
        "updated_at": "2026-12-15T11:00:00Z",
        "sections": {
            "summary": "Grades diabetic retinopathy from fundus photographs into 5 levels",
            "intended_use": (
                "Screening support: flags fundus images that need review by an ophthalmologist."
                " Outputs a grade and per-class probabilities."
            ),
            "out_of_scope": [
                "Final diagnosis without a clinician in the loop",
                "Images from cameras not in the training data, or non-fundus images",
                "Patients under 18 (not represented in the data)",
            ],
            "limitations": (
                "Accuracy on Canon images is 3 points lower and drops further on low-quality images."
                " Proliferative cases are rare (44 in test), so their recall (0.75) has a wide uncertainty."
            ),
            "ethical_considerations": (
                "Images were de-identified before upload. Errors that under-grade disease are the costliest;"
                " the threshold is tuned for recall on Moderate and above."
            ),
            "licence": "Internal use only",
        },
        "training_data": {
            "dataset_uri": "/app/var/data/processed/11",
            "dataset_name": "fundus-2025-clean@v3",
            "samples": 8276,
            "sample_unit": "images",
            "sample_note": "after cleaning",
            "split": "80 / 10 / 10 stratified by grade",
            "notes": "Two camera models: Topcon (62%) and Canon (38%).",
        },
        "metric_labels": {"accuracy": "Accuracy", "macro_f1": "Macro F1"},
        "slices": [
            {
                "name": "All test images",
                "samples": 828,
                "metrics": {"accuracy": 0.903, "macro_f1": 0.844},
                "delta_vs_overall": {"accuracy": 0.0, "macro_f1": 0.0},
                "status": "meets_target",
            },
            {
                "name": "Camera: Topcon",
                "samples": 512,
                "metrics": {"accuracy": 0.921, "macro_f1": 0.866},
                "delta_vs_overall": {"accuracy": 0.018, "macro_f1": 0.022},
                "status": "meets_target",
            },
            {
                "name": "Camera: Canon",
                "samples": 316,
                "metrics": {"accuracy": 0.873, "macro_f1": 0.809},
                "delta_vs_overall": {"accuracy": -0.03, "macro_f1": -0.035},
                "status": "below_target",
            },
            {
                "name": "Image quality: low",
                "samples": 97,
                "metrics": {"accuracy": 0.804, "macro_f1": 0.731},
                "delta_vs_overall": {"accuracy": -0.099, "macro_f1": -0.113},
                "status": "below_target",
            },
        ],
        "facts": [
            {"key": "version", "label": "Version", "value": "v3 · 15 Dec 2026"},
            {"key": "owner", "label": "Owner", "value": "Asha Kumar"},
            {"key": "licence", "label": "Licence", "value": "Internal use only"},
            {"key": "architecture", "label": "Architecture", "value": "ResNet-18, fine-tuned"},
            {"key": "size", "label": "Size", "value": "11.2 MB int8 · 11.7 M params"},
            {"key": "trained_on", "label": "Trained on", "value": "run #11 · 1× RTX 4090"},
            {"key": "input", "label": "Input", "value": "RGB image, 224 × 224"},
            {"key": "output", "label": "Output", "value": "5 grades + probabilities"},
            {"key": "serving", "label": "Serving", "value": "dep-7f3a · Docker"},
        ],
        "usage": {
            "python": (
                "from modelwright import Model\n"
                'm = Model.load("retina-classifier:v3")\n'
                'm.predict("eye.jpg")  # {"grade": "Moderate", "p": 0.71}'
            )
        },
        "evaluation_report_id": "e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a",
        "model_uri": "/app/var/models/optimization/11",
    }
    model_name: str
    version: int
    stage: str = Field(description="ModelVersionSummary.stage")
    owner: str | None = Field(None, description="user display name")
    updated_by: str | None = Field(None)
    updated_at: datetime | None = Field(None)
    sections: ModelCardSections
    training_data: ModelCardTrainingData | None = Field(None)
    metric_labels: dict[str, str] = Field(
        default_factory=dict, description="display names of the slice metrics, e.g. {'macro_f1': 'Macro F1'}"
    )
    slices: list[EvaluationSlice]
    facts: list[ModelCardFact] = Field(description="key facts in display order")
    usage: dict[str, str] = Field(description="snippets keyed by language")
    evaluation_report_id: str | None = Field(None)
    model_uri: str


class ModelCardFact(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"key": "size", "label": "Size", "value": "11.2 MB int8 · 11.7 M params"}
    key: str = Field(
        description="stable key: version, owner, licence, architecture, size, trained_on, input, output, serving"
    )
    label: str
    value: str = Field(description="formatted by the backend")


class ModelCardSections(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "summary": "Grades diabetic retinopathy from fundus photographs into 5 levels",
        "intended_use": "Screening support: flags fundus images that need review by an ophthalmologist.",
        "out_of_scope": [
            "Final diagnosis without a clinician in the loop",
            "Patients under 18 (not represented in the data)",
        ],
        "limitations": "Accuracy on Canon images is 3 points lower...",
        "ethical_considerations": "Images were de-identified before upload.",
        "licence": "Internal use only",
    }
    summary: str = Field(description="one-line description")
    intended_use: str = Field(description="(markdown)")
    out_of_scope: list[str]
    limitations: str = Field(description="(markdown)")
    ethical_considerations: str = Field(description="(markdown)")
    licence: str


class ModelCardTrainingData(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "dataset_uri": "/app/var/data/processed/11",
        "dataset_name": "fundus-2025-clean@v3",
        "samples": 8276,
        "split": "80 / 10 / 10 stratified by grade",
        "notes": "Two camera models: Topcon (62%) and Canon (38%).",
    }
    dataset_uri: str
    dataset_name: str
    samples: int
    sample_unit: str = Field("samples", description="what a sample is, e.g. 'images'")
    sample_note: str | None = Field(None, description="e.g. 'after cleaning'")
    split: str = Field(description="e.g. '80 / 10 / 10 stratified by grade'")
    notes: str | None = Field(None, description="(markdown, editable)")


class ModelCardUpdate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "sections": {
            "summary": "Grades diabetic retinopathy from fundus photographs into 5 levels",
            "intended_use": "Screening support: flags fundus images that need review by an ophthalmologist.",
            "out_of_scope": [
                "Final diagnosis without a clinician in the loop",
                "Patients under 18 (not represented in the data)",
            ],
            "limitations": "Accuracy on Canon images is 3 points lower...",
            "ethical_considerations": "Images were de-identified before upload.",
            "licence": "Internal use only",
        },
        "training_data_notes": "Two camera models: Topcon (62%) and Canon (38%).",
    }
    sections: ModelCardSections = Field(description="full replacement")
    training_data_notes: str | None = Field(None)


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
            "environment": "torch 2.6 · CPU",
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


class MonitoringTile(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "key": "inputs_drifting",
        "label": "Inputs drifting",
        "value": 1,
        "display": "1 of 4",
        "detail": None,
        "status": "warning",
    }
    key: Literal["requests", "error_rate", "latency_p95", "inputs_drifting"]
    label: str
    value: float
    display: str = Field(description="formatted by the backend, e.g. '0.2%', '1 of 4'")
    detail: str | None = Field(None, description="e.g. 'peak 6.1 per minute', 'under 1%'")
    status: Literal["good", "warning", "critical"] | None = Field(None)


class PerClassMetrics(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "Proliferative",
        "support": 44,
        "precision": 0.87,
        "recall": 0.75,
        "f1": 0.8,
    }
    name: str
    support: int
    precision: float
    recall: float
    f1: float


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
        "environment": "torch 2.6 · CPU",
        "data_hash": "sha256:9c41d27a5e0f3b18c6d94e2a7f1b0c85e3d6a9f2b4c7e1d08a5f3b6c9d2e07b",
        "seed": 42,
    }
    code_version: str | None = Field(None, description="git commit of the platform")
    environment: str = Field(description="e.g. 'torch 2.6 · CPU'")
    data_hash: str | None = Field(None, description="sha256 of the training dataset")
    seed: int | None = Field(None)


class Rollout(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "summary": {
            "rollout_id": "ro_5c2e",
            "deployment_id": "7f3a2c1e-9b44-4d2a-8f0e-2b1d6c3a9e10",
            "model_name": "retina-classifier",
            "baseline_version": 3,
            "candidate_version": 4,
            "strategy": "canary",
            "status": "running",
            "candidate_percent": 10,
            "started_at": "2026-12-18T04:10:00Z",
            "started_by": "Chethan",
            "ended_at": None,
        },
        "stages": [
            {
                "percent": 10,
                "soak_minutes": 120,
                "status": "current",
                "started_at": "2026-12-18T04:10:00Z",
                "elapsed_minutes": 80,
                "note": None,
            },
            {"percent": 25, "soak_minutes": 120, "status": "pending", "started_at": None, "note": None},
            {"percent": 50, "soak_minutes": 240, "status": "pending", "started_at": None, "note": None},
            {"percent": 100, "soak_minutes": 0, "status": "pending", "started_at": None, "note": "v3 kept 7 days"},
        ],
        "guardrails": [
            {
                "metric": "error_rate",
                "label": "Error rate",
                "limit": 0.01,
                "status": "passing",
                "candidate_value": 0.001,
                "detail": "v4 0.1% vs limit 1%",
                "min_samples": None,
            },
            {
                "metric": "latency_p95_ms",
                "label": "Latency p95",
                "limit": 120,
                "status": "passing",
                "candidate_value": 80,
                "detail": "v4 80 ms vs limit 120 ms",
                "min_samples": None,
            },
            {
                "metric": "accuracy_on_feedback",
                "label": "Accuracy on labelled feedback",
                "limit": 0.85,
                "status": "watching",
                "candidate_value": None,
                "detail": "38 labelled requests so far; needs 100",
                "min_samples": 100,
            },
        ],
        "rollback_after_minutes": 10,
        "rollback_notifies_team": True,
        "tiles": [
            {"key": "errors_baseline", "label": "Errors v3", "display": "0.2%", "detail": "9 of 4,410"},
            {"key": "errors_candidate", "label": "Errors v4", "display": "0.1%", "detail": "1 of 492"},
            {"key": "agreement", "label": "Agreement v3 ↔ v4", "display": "94%", "detail": "same grade"},
        ],
        "next_action": "promote",
        "next_percent": 25,
    }
    summary: RolloutSummary
    stages: list[RolloutStage]
    guardrails: list[Guardrail]
    rollback_after_minutes: int
    rollback_notifies_team: bool = Field(False, description="the project's members are notified on automatic rollback")
    tiles: list[RolloutComparisonTile]
    next_action: Literal["promote", "complete"] | None = Field(
        None, description="label for the promote button ('Promote to 25%')"
    )
    next_percent: int | None = Field(None)


class RolloutComparisonTile(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "key": "errors_candidate",
        "label": "Errors v4",
        "display": "0.1%",
        "detail": "1 of 492",
    }
    key: Literal["errors_baseline", "errors_candidate", "agreement"]
    label: str
    display: str
    detail: str


class RolloutCreate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "candidate_version": 4,
        "strategy": "canary",
        "stages": [
            {"percent": 10, "soak_minutes": 120},
            {"percent": 25, "soak_minutes": 120},
            {"percent": 50, "soak_minutes": 240},
            {"percent": 100, "soak_minutes": 0},
        ],
        "guardrails": [
            {"metric": "error_rate", "limit": 0.01, "min_samples": None},
            {"metric": "latency_p95_ms", "limit": 120, "min_samples": None},
            {"metric": "accuracy_on_feedback", "limit": 0.85, "min_samples": 100},
        ],
        "rollback_after_minutes": 10,
        "keep_baseline_days": 7,
    }
    candidate_version: int = Field(description="registry version of the same model")
    strategy: Literal["canary", "ab", "blue_green"]
    stages: list[RolloutCreateStagesItem] | None = Field(None)
    guardrails: list[RolloutCreateGuardrailsItem] | None = Field(None)
    rollback_after_minutes: int | None = Field(None, description="guardrail must fail this long")
    keep_baseline_days: int | None = Field(None)


class RolloutCreateGuardrailsItem(Contract):
    metric: str
    limit: float
    min_samples: int | None = Field(None)


class RolloutCreateStagesItem(Contract):
    percent: int
    soak_minutes: int


class RolloutSeries(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "metric": "latency_p95_ms",
        "baseline": ROLLOUT_BASELINE_EXAMPLE,
        "candidate": ROLLOUT_CANDIDATE_EXAMPLE,
    }
    metric: str
    baseline: list[TimePoint]
    candidate: list[TimePoint]


class RolloutStage(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "percent": 10,
        "soak_minutes": 120,
        "status": "current",
        "started_at": "2026-12-18T09:40:00Z",
        "note": None,
    }
    percent: int = Field(description="candidate traffic share, 1..100")
    soak_minutes: int = Field(description="time before the next stage")
    status: Literal["pending", "current", "done"]
    started_at: datetime | None = Field(None)
    elapsed_minutes: int | None = Field(None, description="how long the current stage has run, by the server's clock")
    note: str | None = Field(None, description="e.g. 'v3 kept 7 days' for the final stage")


class RolloutSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "rollout_id": "ro_5c2e",
        "deployment_id": "7f3a2c1e-9b44-4d2a-8f0e-2b1d6c3a9e10",
        "model_name": "retina-classifier",
        "baseline_version": 3,
        "candidate_version": 4,
        "strategy": "canary",
        "status": "running",
        "candidate_percent": 10,
        "started_at": "2026-12-18T04:10:00Z",
        "started_by": "Chethan",
        "ended_at": None,
    }
    rollout_id: str
    deployment_id: str
    model_name: str
    baseline_version: int
    candidate_version: int
    strategy: str
    status: Literal["running", "paused", "completed", "rolled_back", "failed"]
    candidate_percent: int
    started_at: datetime
    started_by: str | None = Field(None)
    ended_at: datetime | None = Field(None)


class TimePoint(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"t": "2026-12-18T14:00:00Z", "v": 140}
    t: datetime = Field(description="bucket start")
    v: float | None = Field(None)


AlertRule.model_rebuild()
ArtifactCategoryCount.model_rebuild()
ArtifactCategoryCounts.model_rebuild()
ArtifactEntry.model_rebuild()
ArtifactFile.model_rebuild()
ArtifactOverview.model_rebuild()
ArtifactFilePreview.model_rebuild()
BatchInferenceSummary.model_rebuild()
BatchPrediction.model_rebuild()
ClassShare.model_rebuild()
ConfusionMatrix.model_rebuild()
DeploymentAlert.model_rebuild()
DeploymentDetail.model_rebuild()
DeploymentHealth.model_rebuild()
DeploymentMonitoring.model_rebuild()
DeploymentSummary.model_rebuild()
DeploymentTraffic.model_rebuild()
DeploymentTryRequest.model_rebuild()
DeploymentTryResponse.model_rebuild()
DriftRow.model_rebuild()
EvaluationMetricTile.model_rebuild()
EvaluationMistake.model_rebuild()
EvaluationReport.model_rebuild()
EvaluationReportSummary.model_rebuild()
EvaluationSlice.model_rebuild()
ExportCheck.model_rebuild()
ExportFormat.model_rebuild()
ExportFormatCatalog.model_rebuild()
ExportRequest.model_rebuild()
Guardrail.model_rebuild()
LeakageCheck.model_rebuild()
ModelCard.model_rebuild()
ModelCardFact.model_rebuild()
ModelCardSections.model_rebuild()
ModelCardTrainingData.model_rebuild()
ModelCardUpdate.model_rebuild()
ModelVersionCreate.model_rebuild()
ModelVersionDetail.model_rebuild()
ModelVersionUpdate.model_rebuild()
MonitoringTile.model_rebuild()
MonitoringBannerLink.model_rebuild()
PerClassMetrics.model_rebuild()
RegisteredModel.model_rebuild()
RegisteredModelCreate.model_rebuild()
RegisteredModelSummary.model_rebuild()
ReproducibilityRecord.model_rebuild()
Rollout.model_rebuild()
RolloutComparisonTile.model_rebuild()
RolloutCreate.model_rebuild()
RolloutCreateGuardrailsItem.model_rebuild()
RolloutCreateStagesItem.model_rebuild()
RolloutSeries.model_rebuild()
RolloutStage.model_rebuild()
RolloutSummary.model_rebuild()
TimePoint.model_rebuild()

ARTIFACT_ENTRIES_EXAMPLE: list[dict[str, Any]] = [
    {
        "uri": "/app/var/models/training/12",
        "name": "training/12",
        "category": "model",
        "status": "running",
        "tag": None,
        "execution_id": "9d2f4b6a-7c1e-4e3a-8b5d-1f0a2c3e4d5b",
        "run_number": 12,
        "created_at": "2026-12-18T08:40:00Z",
    },
    ArtifactEntry.EXAMPLE,
    {
        "uri": "/app/var/models/training/11",
        "name": "training/11",
        "category": "model",
        "status": "succeeded",
        "tag": None,
        "execution_id": "5b1e0c9a-3f1e-4c55-9a51-0f6c2a1d7e11",
        "run_number": 11,
        "created_at": "2026-12-14T15:10:00Z",
    },
    {
        "uri": "/app/var/models/training/9",
        "name": "training/9",
        "category": "model",
        "status": "succeeded",
        "tag": None,
        "execution_id": "2c4d6e8f-1a3b-4c5d-8e9f-0a1b2c3d4e5f",
        "run_number": 9,
        "created_at": "2026-12-10T10:30:00Z",
    },
]

DEPLOYMENTS_EXAMPLE: list[dict[str, Any]] = [
    DeploymentSummary.EXAMPLE,
    {
        "deployment_id": "c41b9e07-5d2a-4f8e-9a63-7e0d1b2c3f48",
        "model_name": "retina-small",
        "model_version": 2,
        "model_uri": "/app/var/models/optimization/8",
        "target": "kubernetes",
        "target_short_label": "Kubernetes manifest",
        "status": "stopped",
        "replicas_ready": 0,
        "replicas_desired": 1,
        "endpoint": None,
        "started_at": None,
        "active_rollout_id": None,
    },
]

ALERTS_EXAMPLE: dict[str, Any] = {
    "items": [
        {
            "alert_id": "al_93f0",
            "severity": "warning",
            "status": "open",
            "message": "Input drift on brightness above 0.2",
            "rule_id": "r_drift",
            "started_at": "2026-12-18T03:42:00Z",
            "resolved_at": None,
        },
        {
            "alert_id": "al_91c2",
            "severity": "warning",
            "status": "resolved",
            "message": "p95 latency spike to 140 ms resolved",
            "rule_id": "r_latency",
            "started_at": "2026-12-18T08:42:00Z",
            "resolved_at": "2026-12-18T08:51:00Z",
        },
        {
            "alert_id": "al_8d17",
            "severity": "critical",
            "status": "resolved",
            "message": "Replica 2 restarted after an out-of-memory error",
            "rule_id": None,
            "started_at": "2026-12-17T16:33:00Z",
            "resolved_at": "2026-12-17T16:33:00Z",
        },
    ],
    "next_cursor": None,
}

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

planned(
    router,
    "GET",
    "/models",
    screen="Models",
    summary="Registered models of the current project with version count and the production/staging version",
    response=list[RegisteredModelSummary],
    example=MODELS_EXAMPLE,
)
planned(
    router,
    "POST",
    "/models",
    screen="Models",
    summary="Register a model (name, task, description) or register a first version from an artifact",
    response=RegisteredModel,
    request=RegisteredModelCreate,
    status_code=201,
)
planned(
    router,
    "GET",
    "/models/{model_name}",
    screen="Models",
    summary="One model: task, class count, source graph and its versions (newest first)",
    response=RegisteredModel,
)
planned(
    router,
    "POST",
    "/models/{model_name}/versions",
    screen="Models",
    summary="Register a new version from a run output (model_uri must be an artifact of the project's runs)",
    response=ModelVersionSummary,
    request=ModelVersionCreate,
    status_code=201,
)
planned(
    router,
    "GET",
    "/models/{model_name}/versions/{version}",
    screen="Models",
    summary="One version: summary, confusion matrix of its latest evaluation, reproducibility record",
    response=ModelVersionDetail,
)
planned(
    router,
    "PATCH",
    "/models/{model_name}/versions/{version}",
    screen="Models",
    summary="Promote or archive a version (Promote v4...) and edit its description",
    response=ModelVersionSummary,
    request=ModelVersionUpdate,
)
planned(
    router,
    "GET",
    "/evaluation/reports",
    screen="Evaluation",
    summary="Evaluation reports of the current project, newest first",
    response=Page[EvaluationReportSummary],
    query={
        "model_uri": "str (optional) - only reports of this model",
        "limit": "int (default 50)",
        "cursor": "str (optional)",
    },
)
planned(
    router,
    "GET",
    "/evaluation/reports/{report_id}",
    screen="Evaluation",
    summary="Full report, optionally with deltas against a baseline report",
    response=EvaluationReport,
    query={"compare_to": "str (optional) - another report_id, or 'previous_version'"},
)
planned(
    router,
    "GET",
    "/evaluation/reports/{report_id}/mistakes",
    screen="Evaluation",
    summary="Hardest mistakes (wrong predictions, most confident first) for the 'All 80' view",
    response=Page[EvaluationMistake],
    query={
        "limit": "int (default 20)",
        "cursor": "str (optional)",
        "true_class": "str (optional)",
        "predicted_class": "str (optional)",
    },
)
planned(
    router,
    "GET",
    "/evaluation/reports/{report_id}/samples/{sample_id}/image",
    screen="Evaluation",
    summary="Thumbnail of an evaluated image (for mistakes tiles)",
    query={"size": "int (optional, default 128) - longest side in px"},
)
planned(
    router,
    "GET",
    "/evaluation/reports/{report_id}/pdf",
    screen="Evaluation",
    summary="Export PDF of the report",
)
planned(
    router,
    "GET",
    "/deployment/deployments",
    screen="Deployments",
    summary="Deployments of the current project with model, target, status and replica readiness",
    response=list[DeploymentSummary],
    example=DEPLOYMENTS_EXAMPLE,
)
planned(
    router,
    "GET",
    "/deployment/deployments/{deployment_id}",
    screen="Deployments",
    summary=(
        "One deployment: summary plus health, 24 h requests/errors, latency, route, auth and usage snippet;"
        " deployment_id 'latest' = the most recently created deployment"
    ),
    response=DeploymentDetail,
)
planned(
    router,
    "POST",
    "/deployment/deployments/{deployment_id}/restart",
    screen="Deployments",
    summary="Restart all replicas",
    response=DeploymentSummary,
    status_code=202,
)
planned(
    router,
    "POST",
    "/deployment/deployments/{deployment_id}/predict",
    screen="Deployments",
    summary="'Try it': proxy one request to the model server's predict route with the stored API key",
    response=DeploymentTryResponse,
    request=DeploymentTryRequest,
)
planned(
    router,
    "GET",
    "/deployment/deployments/{deployment_id}/metrics",
    screen="Monitoring",
    summary=(
        "Traffic tiles, latency series, prediction distribution and drift for a window;"
        " deployment_id 'latest' = the most recently created deployment (sidebar Monitoring row)"
    ),
    response=DeploymentMonitoring,
    query={"window": "Literal['1h','24h','7d','30d'] (default '24h')"},
)
planned(
    router,
    "GET",
    "/deployment/deployments/{deployment_id}/alerts",
    screen="Monitoring",
    summary="Alert events, open first then newest; deployment_id 'latest' = the most recent deployment",
    response=Page[DeploymentAlert],
    query={"status": "Literal['open','resolved'] (optional)", "limit": "int (default 20)", "cursor": "str (optional)"},
    example=ALERTS_EXAMPLE,
)
planned(
    router,
    "GET",
    "/deployment/deployments/{deployment_id}/alert-rules",
    screen="Monitoring",
    summary="Alert rules of a deployment (Alert Rules... dialog)",
    response=list[AlertRule],
)
planned(
    router,
    "PUT",
    "/deployment/deployments/{deployment_id}/alert-rules",
    screen="Monitoring",
    summary="Replace the alert rules",
    response=list[AlertRule],
)
planned(
    router,
    "GET",
    "/batch-inference/jobs",
    screen="BatchInference",
    summary="Batch inference jobs of the project, newest first (the list pane)",
    response=Page[BatchJobListItem],
    query={"limit": "int (default 50)", "cursor": "str (optional)"},
    example=BATCH_JOBS_EXAMPLE,
)
planned(
    router,
    "GET",
    "/batch-inference/jobs/{job_id}/summary",
    screen="BatchInference",
    summary="Live summary of a batch job: counts, throughput, ETA, failed inputs, class histogram, low-confidence count",
    response=BatchInferenceSummary,
)
planned(
    router,
    "GET",
    "/batch-inference/jobs/{job_id}/predictions",
    screen="BatchInference",
    summary="Rows of predictions.jsonl (works while the job runs)",
    response=Page[BatchPrediction],
    example=BATCH_PREDICTIONS_EXAMPLE,
    query={
        "limit": "int (default 20, max 500)",
        "cursor": "str (optional) - opaque line offset",
        "max_confidence": "float (optional) - only rows below this confidence",
    },
)
planned(
    router,
    "GET",
    "/models/{model_name}/versions/{version}/export-formats",
    screen="Export",
    summary="Formats with status for this model version, their option schema, a support check and size estimate",
    response=ExportFormatCatalog,
)
planned(
    router,
    "POST",
    "/models/{model_name}/versions/{version}/exports",
    screen="Export",
    summary="Start an export; result saved as an artifact",
    response=JobAccepted,
    request=ExportRequest,
    status_code=202,
)
planned(
    router,
    "GET",
    "/pipelines/artifacts/summary",
    screen="Artifacts",
    summary="Counts per category for the group list (avoids listing every artifact to count)",
    response=ArtifactCategoryCounts,
)
planned(
    router,
    "GET",
    "/pipelines/artifacts/entries",
    screen="Artifacts",
    summary="Artifacts of one category for the column view (second column), newest first",
    response=list[ArtifactEntry],
    query={"category": "str - one of the summary's categories", "q": "str (optional) - path, step or run"},
    example=ARTIFACT_ENTRIES_EXAMPLE,
)
planned(
    router,
    "GET",
    "/pipelines/artifacts/overview",
    screen="Artifacts",
    summary="One artifact for the preview pane: kind, producing step, storage, users, inputs and its files",
    response=ArtifactOverview,
    query={"uri": "str - the artifact's uri"},
)
planned(
    router,
    "GET",
    "/pipelines/artifacts/preview",
    screen="Artifacts",
    summary="The start of one file of an artifact (text and JSON), for the preview pane",
    response=ArtifactFilePreview,
    query={"uri": "str - the artifact's uri", "file": "str - path relative to the artifact"},
)
planned(
    router,
    "GET",
    "/models/{model_name}/versions/{version}/card",
    screen="ModelCard",
    summary="Model card: editable sections plus generated facts and slice metrics",
    response=ModelCard,
)
planned(
    router,
    "PUT",
    "/models/{model_name}/versions/{version}/card",
    screen="ModelCard",
    summary="Save the editable sections (Edit)",
    response=ModelCard,
    request=ModelCardUpdate,
)
planned(
    router,
    "GET",
    "/models/{model_name}/versions/{version}/card.pdf",
    screen="ModelCard",
    summary="Export PDF",
)
planned(
    router,
    "POST",
    "/deployment/deployments/{deployment_id}/rollouts",
    screen="Rollout",
    summary="Start a rollout of a candidate version onto the deployment",
    response=Rollout,
    request=RolloutCreate,
    status_code=202,
)
planned(
    router,
    "GET",
    "/deployment/deployments/{deployment_id}/rollouts",
    screen="Rollout",
    summary="Rollouts of a deployment, newest first (current one first)",
    response=Page[RolloutSummary],
    query={"limit": "int (default 20)", "cursor": "str (optional)"},
    example={"items": [RolloutSummary.EXAMPLE], "next_cursor": None},
)
planned(
    router,
    "GET",
    "/rollouts/{rollout_id}",
    screen="Rollout",
    summary="One rollout: split, stages, guardrails, comparison tiles",
    response=Rollout,
)
planned(
    router,
    "GET",
    "/rollouts/{rollout_id}/metrics",
    screen="Rollout",
    summary="Per-version latency series since the rollout started",
    response=RolloutSeries,
    query={"metric": "Literal['latency_p95_ms','latency_p50_ms','error_rate'] (default 'latency_p95_ms')"},
)
planned(
    router,
    "POST",
    "/rollouts/{rollout_id}/{action}",
    screen="Rollout",
    summary="Control: pause | resume | promote (advance to next stage now) | rollback",
    response=Rollout,
)
