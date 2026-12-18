"""Planned contracts: ship screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import Contract, Page, planned
from backend.api.planned.common import JobAccepted, ModelVersionSummary

router = APIRouter()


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
        "categories": [
            {"category": "dataset", "label": "Datasets", "count": 6},
            {"category": "checkpoint", "label": "Checkpoints", "count": 9},
        ],
    }
    total: int
    categories: list[ArtifactCategoryCount]


class BatchInferenceSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "job_id": "0412c3d4-5e6f-4a1b-8c9d-0e1f2a3b4c5d",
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
        "class_counts": {"No DR": 1084, "Mild": 297, "Moderate": 501, "Severe": 152, "Proliferative": 85},
        "low_confidence_threshold": 0.6,
        "low_confidence_rows": 214,
        "predictions_uri": "/app/var/data/predictions/0412/predictions.jsonl",
        "error": None,
        "created_at": "2026-12-18T10:20:00Z",
    }
    job_id: str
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
    class_counts: dict[str, int] = Field(description="empty for regression and LMs")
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


class ClassShare(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"label": "Moderate", "reference": 0.23, "current": 0.31}
    label: str
    reference: float = Field(description="share in training data, 0..1")
    current: float = Field(description="share in the window, 0..1")


class ConfusionMatrix(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "labels": ["No DR", "Mild", "Moderate", "Severe", "Proliferative"],
        "matrix": [[402, 12, 4, 0, 0], [9, 88, 11, 1, 0], [3, 10, 171, 7, 1], [0, 1, 9, 52, 4], [0, 0, 2, 9, 33]],
    }
    labels: list[str] = Field(description="class names, row/column order")
    matrix: list[list[int]] = Field(description="rows: true class, columns: predicted")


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
            "status": "healthy",
            "replicas_ready": 2,
            "replicas_desired": 2,
            "endpoint": "http://localhost:49213",
            "started_at": "2026-12-17T07:12:00Z",
            "active_rollout_id": None,
        },
        "target_label": "Docker on this machine",
        "runtime_label": "CPU, int8",
        "routes": ["POST /predict"],
        "api_key_required": True,
        "health": {"status": "ok", "checked_at": "2026-12-18T10:31:48Z", "response_ms": 4.2, "path": "/health"},
        "traffic_24h": {
            "window": "24h",
            "requests": 4812,
            "error_rate": 0.002,
            "latency_p50_ms": 38,
            "latency_p95_ms": 91,
            "peak_per_minute": 6.1,
        },
        "usage": {"curl": 'curl -H "X-API-Key: $KEY" ... http://localhost:49213/predict'},
        "input_kind": "image_folder",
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


class DeploymentHealth(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "status": "ok",
        "checked_at": "2026-12-18T10:31:48Z",
        "response_ms": 4.2,
        "path": "/health",
    }
    status: Literal["ok", "failing", "unknown"]
    checked_at: datetime
    response_ms: float | None = Field(None)
    path: str = Field(description="'/health'")


class DeploymentMonitoring(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "window": "24h",
        "tiles": [
            {
                "key": "inputs_drifting",
                "label": "Inputs drifting",
                "value": 1,
                "display": "1 of 4",
                "detail": None,
                "status": "warning",
            }
        ],
        "latency_p50": [{"t": "2026-12-18T00:00:00Z", "v": 36}],
        "latency_p95": [{"t": "2026-12-18T00:00:00Z", "v": 84}],
        "classes": [{"label": "Moderate", "reference": 0.23, "current": 0.31}],
        "drift": [
            {
                "input": "brightness",
                "measure": "psi",
                "score": 0.24,
                "status": "warning",
                "since": "2026-12-18T09:00:00Z",
            }
        ],
        "banner": 'Input drift on "brightness" (PSI 0.24) since 09:00.',
    }
    window: str
    tiles: list[MonitoringTile]
    latency_p50: list[TimePoint]
    latency_p95: list[TimePoint]
    classes: list[ClassShare] = Field(description="empty for regression and LMs")
    drift: list[DriftRow]
    banner: str | None = Field(None, description="backend-written summary of the worst open alert")


class DeploymentSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "deployment_id": "7f3a2c1e-9b44-4d2a-8f0e-2b1d6c3a9e10",
        "model_name": "retina-classifier",
        "model_version": 3,
        "model_uri": "/app/var/models/optimization/11",
        "target": "docker",
        "status": "healthy",
        "replicas_ready": 2,
        "replicas_desired": 2,
        "endpoint": "http://localhost:49213",
        "started_at": "2026-12-17T07:12:00Z",
        "active_rollout_id": None,
    }
    deployment_id: str = Field(
        description="id of the deployment step (= deployment job id), shown shortened as dep-7f3a"
    )
    model_name: str | None = Field(None, description="registry name, None when the deployed model is not registered")
    model_version: int | None = Field(None)
    model_uri: str
    target: Literal["docker", "kubernetes"] = Field(description="implemented targets only")
    status: Literal["healthy", "degraded", "starting", "stopped", "failed"]
    replicas_ready: int
    replicas_desired: int
    endpoint: str | None = Field(None, description="e.g. http://localhost:49213")
    started_at: datetime | None = Field(None, description="for 'up 1 day 3 h'")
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
    image_url: str | None = Field(None, description="path of the thumbnail endpoint")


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
            "task": "classification",
            "headline": {"accuracy": 0.903, "macro_f1": 0.844},
            "execution_id": "5b1e0c9a-3f1e-4c55-9a51-0f6c2a1d7e11",
            "run_number": 11,
            "created_at": "2026-12-14T16:20:00Z",
        },
        "baseline": {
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
        },
        "tiles": [
            {
                "key": "calibration_error",
                "label": "Calibration error",
                "value": 0.041,
                "unit": None,
                "context": None,
                "delta": -0.008,
                "higher_is_better": False,
            }
        ],
        "per_class": [{"name": "Proliferative", "support": 44, "precision": 0.87, "recall": 0.75, "f1": 0.8}],
        "insights": ["Lowest recall: Proliferative, mostly predicted as Severe."],
        "confusion_matrix": {
            "labels": ["No DR", "Mild", "Moderate", "Severe", "Proliferative"],
            "matrix": [[402, 12, 4, 0, 0], [9, 88, 11, 1, 0], [3, 10, 171, 7, 1], [0, 1, 9, 52, 4], [0, 0, 2, 9, 33]],
        },
        "slices": [
            {
                "name": "Camera: Canon",
                "samples": 316,
                "metrics": {"accuracy": 0.873, "macro_f1": 0.809},
                "delta_vs_overall": {"accuracy": -0.03, "macro_f1": -0.035},
                "status": "below_target",
            }
        ],
        "mistakes_preview": [
            {
                "sample_id": "412",
                "file": "proliferative/img_0412.jpg",
                "true_class": "Proliferative",
                "predicted_class": "Severe",
                "confidence": 0.62,
                "image_url": "/api/v1/evaluation/reports/e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a/samples/412/image",
            }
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
        "message": "Every layer in this graph has an ONNX lowering.",
        "estimated_size_bytes": 44700000,
        "unsupported_components": [],
    }
    supported: bool
    message: str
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
            "message": "Every layer in this graph has an ONNX lowering.",
            "estimated_size_bytes": 44700000,
            "unsupported_components": [],
        },
    }
    id: Literal["onnx", "torchscript", "torch_export", "int8_state_dict", "huggingface", "tensorrt", "coreml", "edge"]
    label: str
    status: Literal["supported", "not_applicable", "coming_soon", "unsupported"]
    reason: str | None = Field(None, description="e.g. 'Not applicable to graph models'")
    fields_: Any = Field(description="option schema in the same shape as the stage catalog fields", alias="fields")
    check: ExportCheck | None = Field(None, description="only for supported formats")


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
                    "message": "Every layer in this graph has an ONNX lowering.",
                    "estimated_size_bytes": 44700000,
                    "unsupported_components": [],
                },
            }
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
            "intended_use": "Screening support: flags fundus images that need review by an ophthalmologist.",
            "out_of_scope": [
                "Final diagnosis without a clinician in the loop",
                "Patients under 18 (not represented in the data)",
            ],
            "limitations": "Accuracy on Canon images is 3 points lower...",
            "ethical_considerations": "Images were de-identified before upload.",
            "licence": "Internal use only",
        },
        "training_data": {
            "dataset_uri": "/app/var/data/processed/11",
            "dataset_name": "fundus-2025-clean@v3",
            "samples": 8276,
            "split": "80 / 10 / 10 stratified by grade",
            "notes": "Two camera models: Topcon (62%) and Canon (38%).",
        },
        "slices": [
            {
                "name": "Camera: Canon",
                "samples": 316,
                "metrics": {"accuracy": 0.873, "macro_f1": 0.809},
                "delta_vs_overall": {"accuracy": -0.03, "macro_f1": -0.035},
                "status": "below_target",
            }
        ],
        "facts": [{"key": "size", "label": "Size", "value": "11.2 MB int8 · 11.7 M params"}],
        "usage": {
            "python": 'from modelwright import Model\nm = Model.load("retina-classifier:v3")\nm.predict("eye.jpg")'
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
    slices: list[EvaluationSlice]
    facts: list[ModelCardFact]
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
        },
        "reproducibility": {
            "code_version": "088b0ae",
            "environment": "torch 2.6 · CPU",
            "data_hash": "sha256:9c41d2...e07b",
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
        "data_hash": "sha256:9c41d2...e07b",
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
            "started_at": "2026-12-18T09:40:00Z",
            "started_by": "Chethan",
            "ended_at": None,
        },
        "stages": [
            {
                "percent": 10,
                "soak_minutes": 120,
                "status": "current",
                "started_at": "2026-12-18T09:40:00Z",
                "note": None,
            }
        ],
        "guardrails": [
            {
                "metric": "latency_p95_ms",
                "label": "Latency p95",
                "limit": 120,
                "status": "passing",
                "candidate_value": 80,
                "detail": "v4 80 ms vs limit 120 ms",
                "min_samples": None,
            }
        ],
        "rollback_after_minutes": 10,
        "tiles": [{"key": "errors_candidate", "label": "Errors v4", "display": "0.1%", "detail": "1 of 492"}],
        "next_action": "promote",
        "next_percent": 25,
    }
    summary: RolloutSummary
    stages: list[RolloutStage]
    guardrails: list[Guardrail]
    rollback_after_minutes: int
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
        "baseline": [{"t": "2026-12-18T09:40:00Z", "v": 90}],
        "candidate": [{"t": "2026-12-18T09:40:00Z", "v": 84}],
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
        "started_at": "2026-12-18T09:40:00Z",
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
)
planned(
    router,
    "GET",
    "/deployment/deployments/{deployment_id}",
    screen="Deployments",
    summary="One deployment: summary plus health, 24 h requests/errors, latency, route, auth and usage snippet",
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
    summary="Traffic tiles, latency series, prediction distribution and drift for a window",
    response=DeploymentMonitoring,
    query={"window": "Literal['1h','24h','7d','30d'] (default '24h')"},
)
planned(
    router,
    "GET",
    "/deployment/deployments/{deployment_id}/alerts",
    screen="Monitoring",
    summary="Alert events, open first then newest",
    response=Page[DeploymentAlert],
    query={"status": "Literal['open','resolved'] (optional)", "limit": "int (default 20)", "cursor": "str (optional)"},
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
