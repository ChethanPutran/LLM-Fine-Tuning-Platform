"""Planned contracts: data train screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar, Literal
from urllib.parse import quote

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import Contract, Page, planned
from backend.api.planned.common import JobAccepted, ModelVersionSummary
from backend.api.run_logs import LogEntry

router = APIRouter()


class Annotation(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "an_78",
        "item_id": "s_04812",
        "user_id": "u_asha",
        "user_name": "Asha",
        "label": "Moderate",
        "boxes": [],
        "created_at": "2026-12-18T10:05:00Z",
    }
    id: str
    item_id: str
    user_id: str
    user_name: str
    label: str
    boxes: list[AnnotationBoxesItem] = Field(description="pixel coordinates")
    created_at: datetime


class AnnotationBoxesItem(Contract):
    x: int
    y: int
    w: int
    h: int
    note: str | None = Field(None)


class AnnotationCreate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"label": "Moderate", "boxes": []}
    label: str
    boxes: list[AnnotationCreateBoxesItem]


class AnnotationCreateBoxesItem(Contract):
    x: int
    y: int
    w: int
    h: int
    note: str | None = Field(None)


class Checkpoint(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "ck_e20",
        "epoch": 20,
        "step": 4140,
        "metrics": {"val_accuracy": 0.906, "val_loss": 0.468},
        "size_bytes": 294649856,
        "state": "kept",
        "is_best": False,
        "is_last": True,
        "uri": "/app/var/models/run-11/checkpoints/epoch-20",
        "created_at": "2026-12-14T11:12:00Z",
    }
    id: str
    epoch: int | None = Field(None)
    step: int
    metrics: dict[str, float]
    size_bytes: int | None = Field(None, description="null once pruned")
    state: Literal["kept", "pruned"]
    is_best: bool
    is_last: bool
    uri: str | None = Field(None, description="artifact uri for download; null once pruned")
    created_at: datetime


# Validation accuracy after each of the run's twenty epochs (the checkpoint chart).
_VAL_ACC_BY_EPOCH = [
    0.62,
    0.71,
    0.76,
    0.79,
    0.81,
    0.833,
    0.85,
    0.858,
    0.866,
    0.874,
    0.88,
    0.886,
    0.893,
    0.897,
    0.902,
    0.906,
    0.912,
    0.908,
    0.905,
    0.906,
]
_BEST_EPOCH, _LAST_EPOCH = 17, 20
_KEPT_EPOCHS = {15, 16, 17, 20}


def _checkpoint(epoch: int) -> dict[str, Any]:
    """The checkpoint saved after one epoch of the example run: kept (with weights) or pruned."""
    acc = _VAL_ACC_BY_EPOCH[epoch - 1]
    kept = epoch in _KEPT_EPOCHS
    return {
        "id": f"ck_e{epoch}",
        "epoch": epoch,
        "step": epoch * 207,
        "metrics": {"val_accuracy": acc, "val_loss": round(1.6 - acc * 1.25, 3)},
        "size_bytes": 294649856 if kept else None,
        "state": "kept" if kept else "pruned",
        "is_best": epoch == _BEST_EPOCH,
        "is_last": epoch == _LAST_EPOCH,
        "uri": f"/app/var/models/run-11/checkpoints/epoch-{epoch}" if kept else None,
        "created_at": "2026-12-14T11:02:00Z",
    }


class CheckpointList(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "execution_id": "9a5e...",
        "run_number": 11,
        "node_id": "train",
        "summary": "retina-finetune · completed · 20 epochs · early stopping did not trigger",
        "metric": "val_accuracy",
        "metric_name": "Validation accuracy",
        "metric_labels": {"val_accuracy": "Val acc", "val_loss": "Val loss"},
        "metric_history": [[n + 1, v] for n, v in enumerate(_VAL_ACC_BY_EPOCH)],
        "best_checkpoint_id": "ck_e17",
        "items": [_checkpoint(e) for e in (20, 17, 16, 15, 14, 13, 12)],
        "retention": {
            "policy": {
                "keep_best": 3,
                "metric": "val_accuracy",
                "mode": "max",
                "keep_last": True,
                "quota_bytes": 5368709120,
            },
            "kept": 4,
            "kept_bytes": 1181116006,
            "pruned": 16,
            "freed_bytes": 4831838208,
            "typical_size_bytes": 293601280,
            "includes": ["weights", "optimizer", "rng"],
            "policy_label": "best 3 by val_acc + last",
        },
        "storage_used_bytes": 1181116006,
        "project_quota_bytes": 5368709120,
        "project_used_bytes": 1181116006,
        "promote_target": {"model_name": "retina-classifier", "next_version": 4},
    }
    execution_id: str = Field(description="the run's id, also when it was requested as 'latest'")
    run_number: int
    node_id: str
    summary: str = Field(description="e.g. 'completed · 20 epochs · early stopping did not trigger'")
    metric: str = Field(description="metric used for best, e.g. 'val_accuracy'")
    metric_name: str | None = Field(
        None, description="The metric in words, for the chart title ('Validation accuracy')"
    )
    metric_labels: dict[str, str] = Field(default_factory=dict, description="Column heading of each metric ('Val acc')")
    metric_history: list[list[float]] = Field(
        default_factory=list, description="[[epoch, value], ...] of the metric for every epoch, saved or not"
    )
    best_checkpoint_id: str | None = Field(None)
    items: list[Checkpoint] = Field(description="kept checkpoints and the most recently pruned ones, newest first")
    retention: CheckpointListRetention
    storage_used_bytes: int
    project_quota_bytes: int | None = Field(None)
    project_used_bytes: int
    promote_target: CheckpointPromoteTarget | None = Field(
        None, description="Registry model the best checkpoint would be promoted to, and the version it would get"
    )


class CheckpointPromoteTarget(Contract):
    model_name: str
    next_version: int


class CheckpointListRetention(Contract):
    policy: CheckpointRetentionPolicy
    kept: int
    kept_bytes: int
    pruned: int
    freed_bytes: int
    typical_size_bytes: int | None = Field(None)
    includes: list[Literal["weights", "optimizer", "rng", "scheduler"]]
    policy_label: str | None = Field(None, description="The policy in words ('best 3 by val_acc + last')")


class CheckpointPromoteRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"model_name": "retina-classifier", "note": "epoch 17, best val_acc"}
    model_name: str = Field(description="registry model to add a version to")
    note: str | None = Field(None)


class CheckpointRetentionPolicy(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "keep_best": 3,
        "metric": "val_accuracy",
        "mode": "max",
        "keep_last": True,
        "quota_bytes": 5368709120,
    }
    keep_best: int
    metric: str
    mode: Literal["max", "min"]
    keep_last: bool
    quota_bytes: int | None = Field(None, description="read only in PUT")


class ClassCount(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"name": "Mild", "count": 2443, "share": 0.07}
    name: str
    count: int
    share: float = Field(description="0..1")
    short_label: str | None = Field(None, description="shorter name under a narrow bar ('Prolif.')")


class DataSourceProvider(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "huggingface",
        "name": "Hugging Face Hub",
        "badge": "HF",
        "badge_color": "#E0A100",
        "kind": "hub",
        "status": "available",
        "note": None,
        "result_types": ["datasets", "models"],
        "sort_options": [
            {"value": "downloads", "label": "Most downloaded"},
            {"value": "updated", "label": "Recently updated"},
        ],
    }
    id: str = Field(description="e.g. 'huggingface'")
    name: str
    badge: str = Field(description="short text for the icon, e.g. 'HF'")
    badge_color: str | None = Field(None, description="Brand colour of the badge (#RRGGBB)")
    kind: Literal["hub", "storage"]
    status: Literal["available", "coming_soon", "plugin"]
    note: str | None = Field(None)
    result_types: list[Literal["datasets", "models"]] = Field(description="hubs only")
    sort_options: list[DataSourceProviderSortOptionsItem] = Field(description="hubs only")


class DataSourceProviderSortOptionsItem(Contract):
    value: str
    label: str


class DatasetProducer(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "execution_id": "6b1c0e5e-6f0a-4c7b-9a43-1f0f2d1f6a10",
        "pipeline_name": "fundus-prep",
        "pipeline_id": "pl_fundus_prep",
        "revision": "3",
    }
    execution_id: str
    pipeline_name: str
    pipeline_id: str | None = Field(None, description="saved data pipeline id, for 'Open data pipeline'")
    revision: str | None = Field(None)


class DatasetQualityCheck(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "near_duplicates",
        "title": "Near-duplicates",
        "method": "perceptual hash distance ≤ 4",
        "status": "review",
        "count": 14,
        "summary": "14 near-duplicates",
        "has_items": True,
    }
    id: str = Field(description="e.g. 'near_duplicates'")
    title: str
    method: str = Field(description="how it was checked")
    status: Literal["good", "review", "failed", "computing", "skipped"]
    count: int | None = Field(None, description="affected items")
    summary: str = Field(description="e.g. '14 near-duplicates'")
    has_items: bool = Field(description="whether /items lists them")
    value_label: str | None = Field(None, description="the figure shown instead of count when it is a rate ('3.1%')")


class DatasetSampleRef(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "sample_id": "s_04812",
        "path": "Moderate/IMG_04812.jpg",
        "label": "Moderate",
        "note": "duplicate of Moderate/IMG_00812.jpg (distance 2)",
        "content_url": "/api/v1/datasets/ds_8f21/samples/s_04812/content",
    }
    sample_id: str
    path: str = Field(description="relative path in the dataset")
    label: str | None = Field(None)
    note: str | None = Field(None, description="e.g. 'duplicate of IMG_00812.jpg (distance 2)'")
    content_url: str = Field(description="/api/v1/datasets/{id}/samples/{sample_id}/content")


class DatasetSplits(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "items": [{"name": "train", "count": 28100, "share": 0.8}],
        "strategy": "Stratified by class · grouped by patient_id",
    }
    items: list[ClassCount] = Field(description="name is the split name")
    strategy: str | None = Field(None, description="readable description of how the split was made")


def _histogram(hid: str, title: str, unit: str, note: str, lo: float, hi: float, counts: list[int]) -> dict[str, Any]:
    """A histogram example with equal bins from lo to hi."""
    width = (hi - lo) / len(counts)
    bins = [
        {"lo": round(lo + i * width, 2), "hi": round(lo + (i + 1) * width, 2), "count": c} for i, c in enumerate(counts)
    ]
    return {"id": hid, "title": title, "unit": unit, "note": note, "bins": bins}


class DatasetStatistics(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "version": "v3",
        "state": "ready",
        "error": None,
        "classes": [
            {"name": "No DR", "count": 4206, "share": 0.5},
            {"name": "Mild", "count": 1094, "share": 0.13},
            {"name": "Moderate", "count": 1935, "share": 0.23},
            {"name": "Severe", "count": 663, "share": 0.079},
            {"name": "Proliferative", "count": 514, "share": 0.061, "short_label": "Prolif."},
        ],
        "imbalance_ratio": 8.2,
        "warnings": [],
        "balance_note": "the Split step oversamples Proliferative in train",
        "splits": {
            "items": [
                {"name": "train", "count": 6730, "share": 0.8},
                {"name": "validation", "count": 841, "share": 0.1},
                {"name": "test", "count": 841, "share": 0.1},
            ],
            "strategy": "Stratified by class · grouped by patient_id",
        },
        "image": {"median_width": 2592, "median_height": 1944, "min_width": 433, "min_height": 289, "channels": "RGB"},
        "histograms": [
            _histogram(
                "longest_side",
                "Image size",
                "px",
                "longest side, px",
                400,
                4000,
                [40, 220, 610, 1450, 2100, 1700, 1020, 640, 330, 160, 80, 40, 12, 6, 3, 1],
            ),
            _histogram(
                "brightness",
                "Brightness",
                "",
                "mean pixel value, 0–255",
                0,
                255,
                [30, 120, 380, 820, 1300, 1620, 1500, 1110, 720, 430, 220, 100, 40, 15, 5, 2],
            ),
        ],
    }
    version: str
    state: Literal["ready", "computing", "failed"]
    error: str | None = Field(None)
    classes: list[ClassCount] = Field(description="empty for unlabelled data")
    imbalance_ratio: float | None = Field(None, description="largest / smallest class")
    balance_note: str | None = Field(None, description="how the data pipeline handles the imbalance, after the ratio")
    warnings: list[str] = Field(
        description="e.g. 'Imbalanced: \"No DR\" is 73%. Consider class weights or resampling.'"
    )
    splits: DatasetSplits | None = Field(None)
    image: ImageStats | None = Field(None, description="only for image data")
    histograms: list[Histogram]


class DatasetSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "ds_8f21",
        "name": "fundus-2025-clean",
        "path": "/app/var/data/datasets/ds_8f21/fundus-2025-clean",
        "kind": "image_folder",
        "size_bytes": 2108674211,
        "files": 8412,
        "created_at": 1765703520.0,
        "project_id": "retina",
        "modality": "image",
        "item_count": 8412,
        "class_count": 5,
        "class_noun": "grades",
        "current_version": "v3",
        "produced_by": {
            "execution_id": "6b1c0e5e-6f0a-4c7b-9a43-1f0f2d1f6a10",
            "pipeline_name": "fundus-prep",
            "pipeline_id": "pl_fundus_prep",
            "revision": "3",
        },
    }
    id: str
    name: str
    path: str = Field(description="server path a stage reads")
    kind: Literal["table", "time_series", "text", "image_folder", "folder", "file"]
    size_bytes: int
    files: int
    created_at: float = Field(description="epoch seconds (existing field)")
    project_id: str
    modality: Literal["image", "text", "table", "other"] | None = Field(None)
    item_count: int | None = Field(None, description="images or rows")
    class_count: int | None = Field(None)
    class_noun: str = Field("classes", description="what the classes are called ('5 grades')")
    current_version: str | None = Field(None, description="version id, e.g. 'v3'")
    produced_by: DatasetProducer | None = Field(None, description="null for uploads")
    used_by_runs: int | None = Field(None, description="runs that read any version of it, from lineage")


class DatasetVersion(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "version": "v3",
        "created_at": "2026-12-14T09:12:00Z",
        "item_count": 8412,
        "note": "current",
        "is_current": True,
        "produced_by": {
            "execution_id": "6b1c0e5e-6f0a-4c7b-9a43-1f0f2d1f6a10",
            "pipeline_name": "fundus-prep",
            "pipeline_id": "pl_fundus_prep",
            "revision": "3",
        },
        "sha256": "c07e5a12b4d9...",
        "parent_version": "v2",
    }
    version: str = Field(description="e.g. 'v3'")
    created_at: datetime
    item_count: int
    note: str = Field(description="e.g. 'bad files removed'")
    is_current: bool
    produced_by: DatasetProducer | None = Field(None)
    sha256: str = Field(description="content hash of the manifest")
    parent_version: str | None = Field(None)


class DatasetVersionDiff(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "from_version": "v2",
        "to_version": "v3",
        "rows_added": 1204,
        "rows_removed": 36,
        "rows_changed": 0,
        "schema_changes": [{"change": "added", "column": "camera", "type": "string"}],
    }
    from_version: str
    to_version: str
    rows_added: int
    rows_removed: int
    rows_changed: int
    schema_changes: list[DatasetVersionDiffSchemaChangesItem]


class DatasetVersionDiffSchemaChangesItem(Contract):
    change: Literal["added", "removed", "type_changed"]
    column: str
    type_: str = Field(alias="type")


class ExecutionAccepted(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"execution_id": "0e7c3d0a-4a43-4c39-9a1e-6e6c1b0f2b12"}
    execution_id: str


def _log_line(line: int, level: str, message: str) -> dict[str, Any]:
    """One line of the failed run's log excerpt."""
    return {
        "line": line,
        "timestamp": "2026-12-13T21:07:12.004Z",
        "level": level,
        "node_id": "train",
        "message": message,
    }


def _gpu_sample(step: int, gb: float) -> dict[str, Any]:
    """One GPU memory sample of the failed training step (about 7 steps a second)."""
    t = datetime(2026, 12, 13, 21, 4, 10) + timedelta(seconds=round(step * 0.14))
    return {
        "t": t.isoformat() + "Z",
        "step": step,
        "gpu_memory_gb": gb,
        "gpu_util": 97.0,
        "cpu_percent": 38.0,
        "ram_gb": 21.0,
    }


class FailureAnalysis(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "node_id": "train",
        "error_type": "torch.OutOfMemoryError",
        "title": "CUDA out of memory: tried to allocate 2.1 GiB",
        "message": "CUDA out of memory. Tried to allocate 2.10 GiB; 1.12 GiB free",
        "explanation": "batch 64 with 12 attention heads needs about 25.6 GB at its peak, more than the 24 GB on this GPU."
        " Memory grew each epoch as activations were cached, and ran out at epoch 3, step 412.",
        "failed_at": {"epoch": 3, "step": 412, "elapsed_seconds": 192},
        "log_excerpt": [
            _log_line(3121, "info", "INFO  epoch 3 step 400  loss 0.612  lr 1.9e-3"),
            _log_line(3122, "info", "INFO  epoch 3 step 410  loss 0.598  lr 1.9e-3"),
            _log_line(3123, "warning", "WARN  allocator: 23.6 GiB reserved of 23.99 GiB"),
            _log_line(3124, "info", "Traceback (most recent call last):"),
            _log_line(3125, "info", '  File "core/lm/trainer.py", line 214, in _step'),
            _log_line(3126, "info", "    loss = model(batch).loss"),
            _log_line(3127, "error", "torch.OutOfMemoryError: CUDA out of memory."),
            _log_line(3128, "error", "  Tried to allocate 2.10 GiB; 1.12 GiB free"),
        ],
        "machine": [
            {"label": "Machine", "value": "lab workstation"},
            {"label": "GPU", "value": "1× RTX 4090 · 24 GB"},
            {"label": "GPU memory", "value": "23.6 GB reserved (98%)"},
            {"label": "GPU utilisation", "value": "97%"},
            {"label": "CPU / RAM", "value": "38% · 21 of 64 GB"},
            {"label": "Driver", "value": "CUDA 12.4 · torch 2.5.1"},
        ],
        "settings_note": "Trial settings: lr 2e-3 · batch 64 · LoRA rank 8 · fp32",
        "run": {
            "number": 10,
            "pipeline_name": "retina-sweep-trial",
            "started_at": "2026-12-13T21:04:00+05:30",
            "ended_at": "2026-12-13T21:07:12+05:30",
            "machine": "lab workstation",
            "steps": [
                {"node_id": "data", "name": "Data", "status": "completed", "note": "fundus-2025-clean v3"},
                {"node_id": "preprocess", "name": "Preprocess", "status": "completed", "note": "cached"},
                {"node_id": "train", "name": "Training", "status": "failed", "note": None},
                {"node_id": "evaluate", "name": "Evaluate", "status": "skipped", "note": "skipped"},
                {"node_id": "optimize", "name": "Optimize", "status": "skipped", "note": "skipped"},
            ],
        },
        "suggested_fixes": [
            {
                "id": "smaller_batch",
                "title": "Retry with batch 32",
                "description": "Estimated peak 13.1 GB. Same effective batch with gradient accumulation 2.",
                "action": "rerun",
                "button_label": "Retry with Batch 32",
                "rerun": {
                    "overrides": {"train": {"batch_size": 32, "gradient_accumulation_steps": 2}},
                    "deterministic": False,
                    "resume_from": None,
                    "reuse_completed_steps": True,
                },
                "primary": True,
            },
            {
                "id": "bf16",
                "title": "Enable bf16 mixed precision",
                "description": "Halves activation memory; estimated peak 14.2 GB at batch 64.",
                "action": "edit_recipe",
                "rerun": None,
                "primary": False,
            },
            {
                "id": "resume",
                "title": "Resume from checkpoint at epoch 2",
                "description": "Keeps 2 finished epochs; applies the change above first.",
                "action": "open_checkpoints",
                "rerun": None,
                "primary": False,
            },
        ],
    }
    node_id: str
    error_type: str = Field(description="exception class, e.g. 'torch.OutOfMemoryError'")
    title: str
    message: str = Field(description="raw error")
    explanation: str | None = Field(None, description="likely cause")
    failed_at: FailureAnalysisFailedAt
    log_excerpt: list[LogEntry] = Field(description="lines around the error")
    machine: list[FailureAnalysisMachineItem] = Field(description="snapshot at failure")
    suggested_fixes: list[SuggestedFix]
    settings_note: str | None = Field(None, description="The failed step's settings in one line, under the machine")
    run: FailureRun | None = Field(None, description="The run's header and step strip")


class FailureRun(Contract):
    number: int = Field(description="per-project run number ('Run #10')")
    pipeline_name: str
    started_at: datetime | None = Field(None)
    ended_at: datetime | None = Field(None)
    machine: str | None = Field(None, description="where it ran")
    steps: list[FailureRunStep]


class FailureRunStep(Contract):
    node_id: str
    name: str
    status: Literal["pending", "running", "completed", "failed", "skipped", "cancelled"]
    note: str | None = Field(
        None,
        description="short line under the name ('cached', the dataset version); the failed step's comes from failed_at",
    )


class FailureAnalysisFailedAt(Contract):
    epoch: int | None = Field(None)
    step: int | None = Field(None)
    elapsed_seconds: int


class FailureAnalysisMachineItem(Contract):
    label: str
    value: str


class FederatedContribution(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "site_id": "site_district",
        "site_name": "District Hospital",
        "samples_used": 1840,
        "weight": 0.15,
        "local_loss": 0.58,
        "update_norm": 1.31,
        "status": "included_late",
        "late_by_seconds": 300,
    }
    site_id: str
    site_name: str
    samples_used: int
    weight: float
    local_loss: float
    update_norm: float
    status: Literal["included", "included_late", "excluded"]
    late_by_seconds: int | None = Field(None)


class FederatedJob(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "fj_01",
        "name": "retina-fed",
        "preview": True,
        "model_label": "ResNet-18",
        "model_graph_id": "mg_retina_resnet18",
        "coordinator": "lab workstation",
        "site_noun": "hospital site",
        "sample_noun": "images",
        "privacy_note": "Patient images never leave the sites. Each site trains locally and sends only model updates, "
        "which are combined with secure aggregation.",
        "status": "running",
        "round": 14,
        "settings": {
            "aggregation": "fedavg",
            "rounds": 50,
            "client_fraction": 1.0,
            "local_epochs": 2,
            "secure_aggregation": True,
            "differential_privacy": {"enabled": True, "epsilon": 8.0, "delta": 1e-05, "clip_norm": 1.0},
        },
        "epsilon_spent": 3.1,
        "sites": [
            {
                "id": "site_stmary",
                "name": "St. Mary’s Eye Hospital",
                "location": "Bengaluru",
                "status": "connected",
                "local_samples": 3240,
                "last_round": 14,
                "last_seen_at": "2026-12-18T10:56:00Z",
                "hardware": "1× A100",
            },
            {
                "id": "site_cityretina",
                "name": "City Retina Clinic",
                "location": "Chennai",
                "status": "connected",
                "local_samples": 1870,
                "last_round": 14,
                "last_seen_at": "2026-12-18T10:54:00Z",
                "hardware": "1× RTX 4090",
            },
            {
                "id": "site_district",
                "name": "District Hospital",
                "location": "Mysuru",
                "status": "slow",
                "local_samples": 920,
                "last_round": 14,
                "last_seen_at": "2026-12-18T10:49:00Z",
                "hardware": "1× T4",
            },
        ],
        "created_at": "2026-12-17T08:00:00Z",
        "as_of": "2026-12-18T11:00:00Z",
    }
    id: str
    name: str
    preview: bool = Field(description="feature is a preview")
    model_label: str
    model_graph_id: str | None = Field(None)
    coordinator: str = Field(description="where the coordinator runs")
    site_noun: str = Field("site", description="What a site is, for the subtitle ('3 hospital sites')")
    sample_noun: str = Field("samples", description="What a site's samples are ('Local images')")
    privacy_note: str | None = Field(None, description="Where the data stays, shown as the banner above the sites")
    status: Literal["pending", "running", "paused", "completed", "stopped", "failed"]
    round: int
    settings: FederatedSettings
    epsilon_spent: float | None = Field(None)
    sites: list[FederatedSite]
    created_at: datetime
    as_of: datetime | None = Field(
        None, description="when the server read this state; relative times such as '4 m ago' count from it"
    )


class FederatedOptions(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "aggregation": [
            {
                "value": "fedavg",
                "label": "FedAvg",
                "description": "Weighted average of site updates",
                "disabled": False,
            },
            {
                "value": "fedprox",
                "label": "FedProx",
                "description": "Adds a proximal term for uneven sites",
                "disabled": False,
            },
        ],
        "defaults": {
            "aggregation": "fedavg",
            "rounds": 50,
            "client_fraction": 1.0,
            "local_epochs": 2,
            "secure_aggregation": True,
            "differential_privacy": {"enabled": True, "epsilon": 8.0, "delta": 1e-05, "clip_norm": 1.0},
        },
        "limits": {
            "rounds": {"min": 1, "max": 1000, "step": 1},
            "client_fraction": {"min": 0.1, "max": 1.0, "step": 0.1},
        },
        "privacy_toggles": [
            {
                "key": "secure_aggregation",
                "label": "Secure aggregation",
                "description": "The coordinator sees only the combined update",
            },
            {
                "key": "differential_privacy",
                "label": "Differential privacy",
                "description": "Noise added to each site update, clip norm 1.0",
            },
        ],
    }
    aggregation: list[FederatedOptionsAggregationItem]
    defaults: FederatedSettings
    limits: dict[str, FederatedOptionsLimits]
    privacy_toggles: list[FederatedOptionsPrivacyTogglesItem]


class FederatedOptionsAggregationItem(Contract):
    value: str
    label: str
    description: str
    disabled: bool


class FederatedOptionsLimits(Contract):
    min: float
    max: float
    step: float


class FederatedOptionsPrivacyTogglesItem(Contract):
    key: str
    label: str
    description: str


class FederatedRound(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"round": 14, "global_accuracy": 0.86, "finished_at": "2026-12-18T10:56:00Z"}
    round: int
    global_accuracy: float | None = Field(None, description="weighted over sites' held-out splits")
    finished_at: datetime | None = Field(None)


# Global accuracy after each of the fourteen rounds so far (GET /federated-jobs/{job_id}/rounds).
FEDERATED_ROUNDS_EXAMPLE = [
    {"round": n + 1, "global_accuracy": acc, "finished_at": None}
    for n, acc in enumerate([0.42, 0.55, 0.61, 0.66, 0.70, 0.72, 0.75, 0.77, 0.79, 0.80, 0.82, 0.84, 0.85, 0.86])
]

# Each site's part in round 14 (GET /federated-jobs/{job_id}/rounds/{round}/contributions).
FEDERATED_CONTRIBUTIONS_EXAMPLE = [
    {
        "site_id": "site_stmary",
        "site_name": "St. Mary’s Eye Hospital",
        "samples_used": 6480,
        "weight": 0.54,
        "local_loss": 0.41,
        "update_norm": 0.82,
        "status": "included",
        "late_by_seconds": None,
    },
    {
        "site_id": "site_cityretina",
        "site_name": "City Retina Clinic",
        "samples_used": 3740,
        "weight": 0.31,
        "local_loss": 0.47,
        "update_norm": 0.95,
        "status": "included",
        "late_by_seconds": None,
    },
    {
        "site_id": "site_district",
        "site_name": "District Hospital",
        "samples_used": 1840,
        "weight": 0.15,
        "local_loss": 0.58,
        "update_norm": 1.31,
        "status": "included_late",
        "late_by_seconds": 300,
    },
]


class FederatedSettings(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "aggregation": "fedavg",
        "rounds": 50,
        "client_fraction": 1.0,
        "local_epochs": 2,
        "secure_aggregation": True,
        "differential_privacy": {"enabled": True, "epsilon": 8.0, "delta": 1e-05, "clip_norm": 1.0},
    }
    aggregation: str = Field(description="one of FederatedOptions.aggregation values")
    rounds: int
    client_fraction: float
    local_epochs: int
    secure_aggregation: bool
    differential_privacy: FederatedSettingsDifferentialPrivacy


class FederatedSettingsDifferentialPrivacy(Contract):
    enabled: bool
    epsilon: float
    delta: float
    clip_norm: float


class FederatedSite(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "site_district",
        "name": "District Hospital",
        "location": "Mysuru",
        "status": "slow",
        "local_samples": 920,
        "last_round": 14,
        "last_seen_at": "2026-12-18T10:49:00Z",
        "hardware": "1× T4",
    }
    id: str
    name: str
    location: str | None = Field(None)
    status: Literal["connected", "slow", "disconnected"]
    local_samples: int
    last_round: int | None = Field(None)
    last_seen_at: datetime | None = Field(None)
    hardware: str | None = Field(None)


class Histogram(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "brightness",
        "title": "Brightness",
        "unit": "",
        "note": "mean pixel value, 0–255",
        "bins": [{"lo": 0, "hi": 16, "count": 30}],
    }
    id: str
    title: str
    unit: str
    note: str
    bins: list[HistogramBinsItem]


class HistogramBinsItem(Contract):
    lo: float
    hi: float
    count: int


class HubFilter(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "task_categories:image-classification",
        "label": "Image classification",
        "group": "Task",
        "suggested": True,
    }
    id: str = Field(description="e.g. 'task_categories:image-classification'")
    label: str
    group: str = Field(description="e.g. 'Task', 'Domain', 'License'")
    suggested: bool = Field(description="pre-selected")


class HubImportRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "ref": "eye-research/aptos-2019-blindness",
        "config": "default",
        "splits": ["train"],
        "dataset_id": None,
        "name": "aptos-2019",
    }
    ref: str
    config: str | None = Field(None)
    splits: list[str] = Field(description="empty = all")
    dataset_id: str | None = Field(None, description="add as a new version of this dataset; null = new dataset")
    name: str | None = Field(None, description="new dataset name")


class HubItemDetails(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "ref": "eye-research/aptos-2019-blindness",
        "configs": [{"name": "default", "splits": [{"name": "train", "rows": 3662}, {"name": "test", "rows": 1928}]}],
        "columns": [{"name": "image", "type": "Image"}, {"name": "label", "type": "ClassLabel"}],
        "size_bytes": 10200547328,
        "license": "CC BY 4.0",
        "gated": False,
        "has_remote_code": False,
    }
    ref: str
    configs: list[HubItemDetailsConfigsItem]
    columns: list[HubItemDetailsColumnsItem]
    size_bytes: int | None = Field(None)
    license: str | None = Field(None)
    gated: bool
    has_remote_code: bool


class HubItemDetailsColumnsItem(Contract):
    name: str
    type_: str = Field(alias="type")


class HubItemDetailsConfigsItem(Contract):
    name: str
    splits: list[HubItemDetailsConfigsItemSplitsItem]


class HubItemDetailsConfigsItemSplitsItem(Contract):
    name: str
    rows: int | None = Field(None)


class HubSearchPage(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"items": [], "next_cursor": None, "total": 23, "query": "diabetic retinopathy"}
    items: list[HubSearchResult]
    query: str | None = Field(None, description="The search text these results answer; the search box shows it")
    next_cursor: str | None = Field(None)
    total: int | None = Field(None, description="'23 results'")


class HubSearchResult(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "ref": "opthal/eyepacs-subset-10k",
        "description": "10,000 graded images, train and test splits.",
        "downloads": 9100,
        "size_bytes": 3650722201,
        "license": "CC BY-NC 4.0",
        "assessment": {"level": "warning", "text": "Non-commercial"},
        "imported": None,
    }
    ref: str
    description: str
    downloads: int | None = Field(None, description="null for a private copy")
    size_bytes: int | None = Field(None)
    license: str | None = Field(None)
    assessment: HubSearchResultAssessment
    imported: HubSearchResultImported | None = Field(None, description="action becomes Open")


class HubSearchResultAssessment(Contract):
    level: Literal["good", "warning", "neutral"]
    text: str


class HubSearchResultImported(Contract):
    dataset_id: str
    version: str
    imported_at: datetime


class ImageStats(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "median_width": 2592,
        "median_height": 1944,
        "min_width": 433,
        "min_height": 289,
        "channels": "RGB",
    }
    median_width: int
    median_height: int
    min_width: int
    min_height: int
    channels: str = Field(description="e.g. 'RGB', 'mixed'")


class LabelingDisagreement(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "item_id": "s_03190",
        "file_name": "IMG_03190.jpg",
        "labels": [{"user_name": "Ravi", "label": "Mild"}, {"user_name": "Asha", "label": "Moderate"}],
    }
    item_id: str
    file_name: str
    labels: list[LabelingDisagreementLabelsItem]


class LabelingDisagreementLabelsItem(Contract):
    user_name: str
    label: str


def _svg_url(svg: str) -> str:
    """An inline SVG as a data URL, for example images (the preview has no sample files to serve)."""
    return "data:image/svg+xml;utf8," + quote(svg)


def _radial(cx: float, cy: float, r: float, stops: list[tuple[str, int, int]]) -> str:
    """A radialGradient with hard colour bands: (colour, from %, to %) per band."""
    marks = "".join(
        f'<stop offset="{a}%" stop-color="{c}"/><stop offset="{b}%" stop-color="{c}"/>' for c, a, b in stops
    )
    return f'<radialGradient id="g" gradientUnits="userSpaceOnUse" cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}">{marks}</radialGradient>'


def _fundus_image() -> str:
    """The example fundus photograph: a 4:3 frame with the retina as a disc, optic disc on the right."""
    cx, cy = 70 + 0.62 * 420, 0.48 * 420
    r = math.hypot(max(cx - 70, 490 - cx), max(cy, 420 - cy))
    bands = [("#F6E0B5", 0, 7), ("#E2A26F", 8, 14), ("#C26B45", 15, 55), ("#8E3F28", 56, 70), ("#1C1C1E", 71, 100)]
    return _svg_url(
        '<svg xmlns="http://www.w3.org/2000/svg" width="560" height="420" viewBox="0 0 560 420">'
        f'<defs>{_radial(cx, cy, r, bands)}</defs><rect width="560" height="420" fill="#1C1C1E"/>'
        '<circle cx="280" cy="210" r="210" fill="url(#g)"/></svg>'
    )


def _fundus_thumb(n: int) -> str:
    """A queue thumbnail of example item n: a small fundus with its own colour and disc position."""
    cx, cy = (0.45 + (n % 4) * 0.05) * 52, (0.45 + (n % 3) * 0.04) * 40
    r = math.hypot(max(cx, 52 - cx), max(cy, 40 - cy))
    tone = ["#C98A6B", "#B5735A", "#D49A7A", "#A86B52", "#C27E60"][n % 5]
    bands = [("#F2D3A8", 0, 10), (tone, 11, 60), ("#1D1D1F", 61, 100)]
    return _svg_url(
        '<svg xmlns="http://www.w3.org/2000/svg" width="52" height="40" viewBox="0 0 52 40">'
        f'<defs>{_radial(cx, cy, r, bands)}</defs><rect width="52" height="40" fill="url(#g)"/></svg>'
    )


class LabelingItem(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "item_id": "s_04812",
        "file_name": "IMG_04812.jpg",
        "width": 2048,
        "height": 1536,
        "metadata": {"camera": "Canon"},
        "content_url": _fundus_image(),
        "position": 1241,
        "total": 2000,
        "suggestion": {
            "label": "Moderate",
            "confidence": 0.54,
            "scores": [
                {"label": "No DR", "score": 0.04},
                {"label": "Mild", "score": 0.21},
                {"label": "Moderate", "score": 0.54},
                {"label": "Severe", "score": 0.18},
                {"label": "Proliferative", "short_label": "Prolif.", "score": 0.03},
            ],
            "reason": "Low confidence, so it is early in the queue (active learning).",
        },
        "annotations": [
            {
                "id": "an_77",
                "item_id": "s_04812",
                "user_id": "u_ravi",
                "user_name": "Ravi",
                "label": "Moderate",
                "boxes": [{"x": 768, "y": 878, "w": 183, "h": 146, "note": "Hemorrhage region"}],
                "created_at": "2026-12-18T10:02:00Z",
            }
        ],
    }
    item_id: str
    file_name: str
    width: int
    height: int
    metadata: dict[str, str] = Field(description="e.g. camera")
    content_url: str = Field(
        description="/api/v1/datasets/{id}/samples/{sample_id}/content; any image URL (the example inlines a drawing)"
    )
    position: int
    total: int
    suggestion: LabelingItemSuggestion | None = Field(None)
    annotations: list[Annotation]


class LabelingItemSuggestion(Contract):
    label: str
    confidence: float
    scores: list[LabelingItemSuggestionScoresItem]
    reason: str


class LabelingItemSuggestionScoresItem(Contract):
    label: str
    short_label: str | None = Field(None, description="Shorter class name for the narrow score list ('Prolif.')")
    score: float


class LabelingQueueItem(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "item_id": "s_04812",
        "position": 1241,
        "state": "current",
        "model_confidence": 0.54,
        "thumbnail_url": "/api/v1/datasets/ds_9a10/samples/s_04812/content?thumb=96",
    }
    item_id: str
    position: int = Field(description="1-based")
    state: Literal["labelled", "current", "pending", "skipped"]
    model_confidence: float | None = Field(None)
    thumbnail_url: str


def _queued(n: int, state: str, confidence: float | None) -> dict[str, Any]:
    """One item of the labeling queue example."""
    item = f"s_{4810 + n:05d}"
    return {
        "item_id": item,
        "position": 1239 + n,
        "state": state,
        "model_confidence": confidence,
        "thumbnail_url": _fundus_thumb(n),
    }


# The queue strip: two labelled items, the current one, and the next seven by rising model confidence.
LABELING_QUEUE_EXAMPLE = {
    "items": [
        _queued(0, "labelled", None),
        _queued(1, "labelled", None),
        _queued(2, "current", 0.54),
        *[_queued(i, "pending", round(0.4 + i * 0.04, 2)) for i in range(3, 10)],
    ],
    "next_cursor": "q_1250",
}


class LabelingSaveVersionRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"note": "1,240 graded images", "resolve_disagreements": "exclude"}
    note: str
    resolve_disagreements: Literal["exclude", "majority", "first"] = Field(
        description="how items with conflicting labels are written"
    )


class LabelingTask(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "lt_21",
        "name": "fundus-unlabelled",
        "dataset_id": "ds_9a10",
        "dataset_version": "v1",
        "task_label": "DR grade",
        "classes": [
            {"name": "No DR", "key": "1"},
            {"name": "Mild", "key": "2"},
            {"name": "Moderate", "key": "3"},
            {"name": "Severe", "key": "4"},
            {"name": "Proliferative", "key": "5"},
        ],
        "tools": ["class", "box"],
        "tool_keys": {"box": "B"},
        "class_noun": "grade",
        "queue_order": "uncertainty",
        "labelled": 1240,
        "total": 2000,
        "labelers": [
            {"user_id": "u_ravi", "name": "Ravi", "initials": "RV", "labelled": 712},
            {"user_id": "u_asha", "name": "Asha", "initials": "AK", "labelled": 528},
        ],
        "agreement": {"metric": "cohen_kappa", "value": 0.82, "rating": "good"},
        "disagreements": 17,
        "export_formats": [{"value": "label_studio", "label": "Label Studio"}],
        "created_at": "2026-12-10T08:00:00Z",
    }
    id: str
    name: str
    dataset_id: str
    dataset_version: str
    task_label: str = Field(description="e.g. 'DR grade'")
    classes: list[LabelingTaskClassesItem] = Field(description="keyboard keys come from the backend")
    tools: list[Literal["class", "box"]]
    tool_keys: dict[str, str] = Field(
        default_factory=dict, description="Keyboard key of each drawing tool ('box': 'B')"
    )
    class_noun: str | None = Field(None, description="What a class is called in shortcuts ('1–5 grade')")
    queue_order: Literal["uncertainty", "random", "sequential"]
    labelled: int
    total: int
    labelers: list[LabelingTaskLabelersItem]
    agreement: LabelingTaskAgreement | None = Field(None)
    disagreements: int
    export_formats: list[LabelingTaskExportFormatsItem]
    created_at: datetime


class LabelingTaskAgreement(Contract):
    metric: Literal["cohen_kappa"]
    value: float
    rating: Literal["poor", "fair", "good", "excellent"]


class LabelingTaskClassesItem(Contract):
    name: str
    key: str


class LabelingTaskCreate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "fundus-unlabelled",
        "dataset_id": "ds_9a10",
        "dataset_version": None,
        "task_label": "DR grade",
        "classes": ["No DR", "Mild", "Moderate", "Severe", "Proliferative"],
        "tools": ["class", "box"],
        "queue_order": "uncertainty",
        "suggestion_model": "/app/var/models/run-11/model",
    }
    name: str
    dataset_id: str
    dataset_version: str | None = Field(None)
    task_label: str
    classes: list[str]
    tools: list[Literal["class", "box"]]
    queue_order: Literal["uncertainty", "random", "sequential"]
    suggestion_model: str | None = Field(None, description="model artifact uri used for suggestions and uncertainty")


class LabelingTaskExportFormatsItem(Contract):
    value: str
    label: str


class LabelingTaskLabelersItem(Contract):
    user_id: str
    name: str
    initials: str
    labelled: int


class Recipe(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "rc_resnet18_ft",
        "name": "ResNet-18 fine-tune",
        "revision": 9,
        "sha256": "41ab07c3e9f2...",
        "model_graph_id": "mg_retina_resnet18",
        "model_graph_name": "retina-resnet18",
        "graph_revision": "7",
        "model_name": None,
        "dataset_id": "ds_8f21",
        "dataset_name": "fundus-2025-clean",
        "dataset_version": "v3",
        "settings": {
            "optimizer": "adamw",
            "learning_rate": 0.0003,
            "weight_decay": 0.01,
            "scheduler": "cosine",
            "warmup_steps": 500,
            "batch_size": 32,
            "gradient_accumulation_steps": 2,
            "num_epochs": 20,
            "mixed_precision": "bf16",
            "grad_clip_enabled": True,
            "grad_clip": 1.0,
            "early_stopping": True,
            "early_stopping_patience": 5,
            "early_stopping_metric": "val_accuracy",
            "label_smoothing": 0.1,
            "checkpoint_every": "epoch",
            "keep_best": 3,
            "keep_best_metric": "val_accuracy",
            "resume_on_failure": True,
            "seed": 42,
            "deterministic": False,
            "training_loop": "standard",
            "loss": "cross_entropy",
            "class_weights": "from_data",
            "distributed_strategy": "single",
        },
        "yaml": "optimizer: adamw\nlearning_rate: 0.0003\n...",
        "edits_since_last_run": 3,
        "last_execution_id": "0e7c3d0a-4a43-4c39-9a1e-6e6c1b0f2b12",
        "updated_at": "2026-12-18T09:40:00Z",
    }
    id: str
    name: str
    revision: int
    sha256: str = Field(description="hash of the settings, used by the run record")
    model_graph_id: str | None = Field(None)
    model_graph_name: str | None = Field(None, description="Display name of the bound Model Studio graph")
    graph_revision: str | None = Field(None)
    model_name: str | None = Field(None, description="Hugging Face model for LM recipes")
    dataset_id: str | None = Field(None)
    dataset_name: str | None = Field(None, description="Display name of the bound dataset")
    dataset_version: str | None = Field(None)
    settings: dict[str, Any] = Field(description="keys are training stage catalog field keys")
    yaml: str
    edits_since_last_run: int
    last_execution_id: str | None = Field(None)
    updated_at: datetime


class RecipeEstimate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "basis": "dry_run",
        "device_label": "RTX 4090 24 GB",
        "memory_label": "VRAM",
        "peak_memory_gb": 6.8,
        "device_memory_gb": 24.0,
        "memory_breakdown_gb": {"weights": 0.1, "optimizer": 0.1, "activations": 5.9, "workspace": 0.7},
        "effective_batch": 64,
        "total_steps": 4140,
        "minutes_per_run": 25.0,
        "throughput": {"value": 330, "unit": "images/s"},
        "cost": {"amount": 0.42, "currency": "USD", "basis": "on-prem rate"},
        "parameters": {"total": 11200000, "trainable": 11200000},
        "lr_schedule": [
            [0, 0.0],
            [207, 0.000129],
            [414, 0.000257],
            [621, 0.000299],
            [828, 0.000293],
            [1035, 0.000283],
            [1242, 0.000269],
            [1449, 0.000251],
            [1656, 0.00023],
            [1863, 0.000206],
            [2070, 0.000181],
            [2277, 0.000154],
            [2484, 0.000128],
            [2691, 0.000102],
            [2898, 7.76e-05],
            [3105, 5.55e-05],
            [3312, 3.64e-05],
            [3519, 2.08e-05],
            [3726, 9.39e-06],
            [3933, 2.37e-06],
            [4140, 0.0],
        ],
        "fits": [
            {
                "compute_target_id": "gpu-box-1",
                "label": "gpu-box-1 · RTX 4090 24 GB",
                "verdict": "fits",
                "estimated_minutes": 25.0,
                "note": None,
            },
            {
                "compute_target_id": "lab-a100",
                "label": "lab-a100 · A100 40 GB",
                "verdict": "fits",
                "estimated_minutes": 14.0,
                "note": None,
            },
            {
                "compute_target_id": "laptop",
                "label": "laptop · RTX 3060 6 GB",
                "verdict": "fits_with_changes",
                "estimated_minutes": None,
                "note": "batch 16",
            },
            {
                "compute_target_id": "mac-mini",
                "label": "mac-mini · CPU only",
                "verdict": "too_slow",
                "estimated_minutes": None,
                "note": "too slow",
            },
        ],
        "suggestions": [
            {
                "text": "Batch 64 per device also fits on the RTX 4090 and would drop gradient accumulation.",
                "settings_patch": {"batch_size": 64, "gradient_accumulation_steps": 1},
            }
        ],
    }
    basis: Literal["dry_run", "formula"] = Field(description="how it was worked out")
    device_label: str = Field(description="device the dry run used")
    memory_label: str = Field("memory", description="What peak memory is of: 'VRAM' on a GPU, 'RAM' on CPU")
    peak_memory_gb: float
    device_memory_gb: float | None = Field(None)
    memory_breakdown_gb: RecipeEstimateMemoryBreakdownGb
    effective_batch: int
    total_steps: int
    minutes_per_run: float | None = Field(None)
    throughput: RecipeEstimateThroughput | None = Field(None)
    cost: RecipeEstimateCost | None = Field(None)
    parameters: RecipeEstimateParameters
    lr_schedule: list[list[float]] = Field(description="[[step, learning_rate], ...] ≤ 100 points for the curve")
    fits: list[RecipeFit]
    suggestions: list[RecipeEstimateSuggestionsItem]


class RecipeEstimateCost(Contract):
    amount: float
    currency: str
    basis: str


class RecipeEstimateMemoryBreakdownGb(Contract):
    weights: float
    optimizer: float
    activations: float
    workspace: float


class RecipeEstimateParameters(Contract):
    total: int
    trainable: int


class RecipeEstimateRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"settings": {"batch_size": 64, "gradient_accumulation_steps": 1}}
    settings: dict[str, Any] | None = Field(
        None, description="unsaved form values to estimate; null = the saved revision"
    )


class RecipeEstimateSuggestionsItem(Contract):
    text: str
    settings_patch: dict[str, Any]


class RecipeEstimateThroughput(Contract):
    value: float
    unit: str


class RecipeFit(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "compute_target_id": "lab-a100",
        "label": "lab-a100 · A100 40 GB",
        "verdict": "fits",
        "estimated_minutes": 14.0,
        "note": None,
    }
    compute_target_id: str = Field(description="id from the compute registry")
    label: str
    verdict: Literal["fits", "fits_with_changes", "does_not_fit", "too_slow"]
    estimated_minutes: float | None = Field(None)
    note: str | None = Field(None)


class RecipeFormOption(Contract):
    value: Any
    label: str
    description: str | None = Field(None, description="Second line of a card option ('data parallel, 1–8 GPUs')")
    available: bool = Field(True, description="False = shown as 'coming soon' and not selectable")


class RecipeFormField(Contract):
    key: str = Field(description="Settings key the control edits")
    label: str
    control: Literal["select", "picker", "number", "text", "segmented", "switch", "cards"] = Field(
        description="picker: a choice drawn as a plain field (no arrow) that opens its options"
    )
    options: list[RecipeFormOption] | None = Field(None, description="Choices of select, segmented and cards controls")
    switch_key: str | None = Field(None, description="Boolean setting shown as a switch before the input (on = used)")
    prefix: str | None = Field(None, description="Text between the switch and the input ('patience')")
    suffix: str | None = Field(
        None, description="Hint after the input, worked out for this recipe ('→ effective batch 64')"
    )
    width: int | None = Field(
        None, description="Input text width in px, without its padding and border; null = fill the row"
    )
    decimals: int | None = Field(
        None, description="Decimals a number shows ('1.0'); null = as stored, small values as 3e-4"
    )


class RecipeFormSection(Contract):
    title: str
    fields: list[RecipeFormField]
    full_width: bool = Field(False, description="Spans both columns of the form")
    chart: Literal["lr_schedule"] | None = Field(None, description="A chart drawn under the fields from the estimate")


def _opts(*pairs: tuple[Any, str]) -> list[dict[str, Any]]:
    return [{"value": v, "label": label, "description": None, "available": True} for v, label in pairs]


def _field(key: str, label: str, control: str, **extra: Any) -> dict[str, Any]:
    """One field of the recipe form example, with the optional parts left empty."""
    base: dict[str, Any] = {"options": None, "switch_key": None, "prefix": None, "suffix": None, "width": None}
    return {"key": key, "label": label, "control": control, **base, "decimals": None, **extra}


# The form of the example recipe (GET /recipes/{recipe_id}/form): the training settings grouped as the editor shows them.
RECIPE_FORM_EXAMPLE: list[dict[str, Any]] = [
    {
        "title": "Optimisation",
        "full_width": False,
        "chart": "lr_schedule",
        "fields": [
            _field("optimizer", "Optimizer", "select", options=_opts(("adamw", "AdamW"), ("sgd", "SGD"))),
            _field("learning_rate", "Learning rate", "number"),
            _field("weight_decay", "Weight decay", "number"),
            _field(
                "scheduler",
                "Scheduler",
                "picker",
                options=_opts(("cosine", "Cosine · warmup 500 steps"), ("linear", "Linear · warmup 500 steps")),
            ),
        ],
    },
    {
        "title": "Batch",
        "full_width": False,
        "chart": None,
        "fields": [
            _field("batch_size", "Batch size", "number", width=70, suffix="per device"),
            _field(
                "gradient_accumulation_steps", "Grad accumulation", "number", width=70, suffix="→ effective batch 64"
            ),
            _field("num_epochs", "Epochs", "number", width=70, suffix="≈ 4,140 steps"),
            _field(
                "mixed_precision",
                "Precision",
                "segmented",
                options=_opts(("no", "fp32"), ("fp16", "fp16"), ("bf16", "bf16")),
            ),
        ],
    },
    {
        "title": "Regularisation",
        "full_width": False,
        "chart": None,
        "fields": [
            _field(
                "grad_clip",
                "Gradient clipping",
                "number",
                switch_key="grad_clip_enabled",
                width=60,
                decimals=1,
                suffix="max norm",
            ),
            _field(
                "early_stopping_patience",
                "Early stopping",
                "number",
                switch_key="early_stopping",
                prefix="patience",
                width=40,
                suffix="on val_acc ↑",
            ),
            _field("label_smoothing", "Label smoothing", "number", width=60),
        ],
    },
    {
        "title": "Checkpointing",
        "full_width": False,
        "chart": None,
        "fields": [
            _field(
                "checkpoint_every",
                "Save",
                "segmented",
                options=_opts(("epoch", "Every epoch"), ("steps", "Every N steps")),
            ),
            _field("keep_best", "Keep", "number", prefix="best", width=40, suffix="by val_acc, plus last"),
            _field("resume_on_failure", "Resume on failure", "switch", suffix="from latest checkpoint"),
        ],
    },
    {
        "title": "Reproducibility",
        "full_width": False,
        "chart": None,
        "fields": [
            _field("seed", "Seed", "number", width=70, suffix="Python, NumPy, torch, data loader"),
            _field("deterministic", "Deterministic", "switch", suffix="about 12% slower when on"),
        ],
    },
    {
        "title": "Loop",
        "full_width": False,
        "chart": None,
        "fields": [
            _field(
                "training_loop",
                "Training loop",
                "segmented",
                options=_opts(("standard", "Standard supervised"), ("custom", "Custom loop")),
            ),
            _field(
                "loss", "Loss", "picker", options=_opts(("cross_entropy", "Cross-entropy · class weights from data"))
            ),
        ],
    },
    {
        "title": "Distributed strategy",
        "full_width": True,
        "chart": None,
        "fields": [
            _field(
                "distributed_strategy",
                "Distributed strategy",
                "cards",
                options=[
                    {"value": "single", "label": "Single GPU", "description": "1× RTX 4090", "available": True},
                    {"value": "ddp", "label": "DDP", "description": "data parallel, 1–8 GPUs", "available": True},
                    {
                        "value": "fsdp",
                        "label": "FSDP",
                        "description": "sharded params and optimizer",
                        "available": True,
                    },
                    {"value": "tensor", "label": "Tensor parallel", "description": "coming soon", "available": False},
                    {
                        "value": "pipeline",
                        "label": "Pipeline parallel",
                        "description": "coming soon",
                        "available": False,
                    },
                ],
            ),
        ],
    },
]


class RecipeRunRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"compute_target_id": "gpu-box-1", "evaluate": True}
    compute_target_id: str | None = Field(None, description="null = scheduler decides")
    evaluate: bool = Field(description="add an evaluation step, default true")


class RecipeSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "rc_resnet18_ft",
        "name": "ResNet-18 fine-tune",
        "revision": 9,
        "model_graph_id": "mg_retina_resnet18",
        "dataset_id": "ds_8f21",
        "updated_at": "2026-12-18T09:40:00Z",
    }
    id: str
    name: str
    revision: int
    model_graph_id: str | None = Field(None)
    dataset_id: str | None = Field(None)
    updated_at: datetime


class RecipeWrite(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "ResNet-18 fine-tune",
        "model_graph_id": "mg_retina_resnet18",
        "graph_revision": "7",
        "model_name": None,
        "dataset_id": "ds_8f21",
        "dataset_version": "v3",
        "settings": {"learning_rate": 0.0003},
        "yaml": None,
    }
    name: str
    model_graph_id: str | None = Field(None)
    graph_revision: str | None = Field(None)
    model_name: str | None = Field(None)
    dataset_id: str | None = Field(None)
    dataset_version: str | None = Field(None)
    settings: dict[str, Any] | None = Field(None)
    yaml: str | None = Field(None, description="exactly one of settings / yaml")


class ReproducibilityCheck(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "hardware_available",
        "title": "Same hardware class available",
        "detail": "gpu-box-1 · RTX 4090",
        "status": "good",
    }
    id: str
    title: str
    detail: str
    status: Literal["good", "warning", "failed"]


class RerunRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "overrides": {"train": {"batch_size": 32, "gradient_accumulation_steps": 2}},
        "deterministic": False,
        "resume_from": {"node_id": "train", "checkpoint_id": "ck_e2"},
        "reuse_completed_steps": True,
    }
    overrides: dict[str, dict[str, Any]] = Field(description="node_id → settings patch")
    deterministic: bool = Field(description="default false")
    resume_from: RerunRequestResumeFrom | None = Field(None)
    reuse_completed_steps: bool = Field(description="default true")


class RerunRequestResumeFrom(Contract):
    node_id: str
    checkpoint_id: str


class RunComparison(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "execution_id": "9a5e...",
        "other_execution_id": "c41b...",
        "run_number": 11,
        "other_run_number": 14,
        "metrics": [
            {"name": "val_accuracy", "label": "Val accuracy", "value": 0.912, "other_value": 0.909, "diff": -0.003},
            {"name": "macro_f1", "label": "Macro F1", "value": 0.871, "other_value": 0.868, "diff": -0.003},
            {"name": "val_loss", "label": "Val loss", "value": 0.461, "other_value": 0.464, "diff": 0.003},
        ],
        "tolerance": 0.005,
        "matched": True,
    }
    execution_id: str
    other_execution_id: str
    run_number: int
    other_run_number: int
    metrics: list[RunComparisonMetricsItem]
    tolerance: float
    matched: bool


class RunComparisonMetricsItem(Contract):
    name: str
    label: str
    value: float | None = Field(None)
    other_value: float | None = Field(None)
    diff: float | None = Field(None)


class RunDetail(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "execution_id": "0e7c3d0a-4a43-4c39-9a1e-6e6c1b0f2b12",
        "number": 12,
        "pipeline_name": "retina-classifier",
        "project_id": "retina",
        "status": "running",
        "started_at": "2026-12-18T04:36:00Z",
        "ended_at": None,
        "started_by": {"user_id": "u_chethan04", "name": "Chethan"},
        "error": None,
        "control": None,
        "seed": 42,
        "code_commit": "5323ed9",
        "previous_execution_id": "9a5e...",
        "previous_number": 11,
        "origin": {
            "kind": "recipe",
            "recipe_id": "rc_resnet18_ft",
            "sweep_id": None,
            "trial_number": None,
            "params": None,
            "rerun_of": None,
        },
        "machine": "gpu-box-1",
        "steps": [
            {
                "node_id": "train",
                "name": "Train",
                "type": "training",
                "status": "running",
                "started_at": "2026-12-18T10:07:29Z",
                "ended_at": None,
                "progress": 63.0,
                "message": "epoch 19/30",
                "error": None,
                "settings": {"num_epochs": 30},
                "outputs": {},
                "depends_on": ["model_graph", "preprocess"],
                "epoch": 19,
                "epochs_total": 30,
                "eta_seconds": 240,
                "memory_used_gb": 9.4,
                "memory_reserved_gb": 12.0,
            }
        ],
    }
    execution_id: str
    number: int = Field(description="per-project run number ('Run #12')")
    pipeline_name: str
    project_id: str
    status: Literal["pending", "running", "paused", "completed", "failed", "cancelled"]
    started_at: datetime | None = Field(None)
    ended_at: datetime | None = Field(None)
    started_by: RunDetailStartedBy | None = Field(None)
    error: str | None = Field(None)
    control: dict[str, Any] | None = Field(None, description="existing control state")
    seed: int | None = Field(None)
    code_commit: str | None = Field(None)
    previous_execution_id: str | None = Field(None, description="previous run of the same pipeline, for 'vs run #11'")
    previous_number: int | None = Field(None)
    origin: RunDetailOrigin | None = Field(None)
    machine: str | None = Field(None, description="worker/compute target label")
    steps: list[RunStep]


class RunDetailOrigin(Contract):
    kind: Literal["recipe", "sweep_trial", "rerun", "pipeline"]
    recipe_id: str | None = Field(None)
    sweep_id: str | None = Field(None)
    trial_number: int | None = Field(None)
    params: dict[str, Any] | None = Field(None)
    rerun_of: str | None = Field(None)


class RunDetailStartedBy(Contract):
    user_id: str
    name: str


class RunRecord(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "execution_id": "9a5e…",
        "run_number": 11,
        "inputs": [
            {
                "kind": "model_graph",
                "label": "retina-resnet18 rev 7",
                "ref": "mg_retina_resnet18@7",
                "sha256": "9f2c41e8a7d0…",
            },
            {"kind": "recipe", "label": "resnet18-finetune", "ref": "rc_resnet18_ft@9", "sha256": "41ab07c3e9f2…"},
            {"kind": "dataset", "label": "fundus-2025-clean@v3", "ref": "ds_8f21@v3", "sha256": "c07e5a12b4d9…"},
            {
                "kind": "container_image",
                "label": "modelwright/trainer",
                "ref": "modelwright/trainer@sha256:7d1e0b9fa3c2…",
                "sha256": "7d1e0b9fa3c2…",
            },
            {"kind": "package_lock", "label": "uv.lock", "ref": "uv.lock", "sha256": "e5a90c2d7718…"},
            {"kind": "code_commit", "label": "ddc8339 · main", "ref": "ddc8339", "sha256": None},
        ],
        "seeds": [
            {"name": "global", "label": "global", "value": "42"},
            {"name": "data_loader", "label": "data loader", "value": "42"},
            {"name": "cuda", "label": "CUDA", "value": "42"},
        ],
        "deterministic": False,
        "cudnn_benchmark": True,
        "hardware": "1× NVIDIA RTX 4090 24 GB · CUDA 12.4 · driver 550.54",
        "software": [
            {"name": "python", "label": "Python", "value": "3.12.7"},
            {"name": "torch", "label": "torch", "value": "2.5.1"},
            {"name": "torchvision", "label": "torchvision", "value": "0.20.1"},
        ],
        "started_by": {"user_id": "u_chethan", "name": "Chethan"},
        "started_at": "2026-12-14T04:32:00Z",
        "checks": [
            {
                "id": "inputs_pinned",
                "title": "All inputs pinned by hash",
                "detail": "graph, recipe, dataset, image, lock file",
                "status": "good",
            },
            {
                "id": "artifacts_stored",
                "title": "Artifacts still stored",
                "detail": "dataset v3 and raw upload set present",
                "status": "good",
            },
            {
                "id": "deterministic",
                "title": "Deterministic mode was off",
                "detail": "a re-run may differ slightly",
                "status": "warning",
            },
            ReproducibilityCheck.EXAMPLE,
        ],
        "reruns": [{"execution_id": "c41b…", "run_number": 14, "started_at": "2026-12-16T09:00:00Z"}],
    }
    execution_id: str
    run_number: int
    inputs: list[RunRecordInputsItem]
    seeds: list[RunRecordValue] = Field(description="global, data_loader, cuda, in display order")
    deterministic: bool
    cudnn_benchmark: bool
    hardware: str
    software: list[RunRecordValue] = Field(description="python, torch, torchvision, cuda, driver, in display order")
    started_by: RunRecordStartedBy | None = Field(None)
    started_at: datetime
    checks: list[ReproducibilityCheck]
    reruns: list[RunRecordRerunsItem]


class RunRecordInputsItem(Contract):
    kind: Literal["model_graph", "recipe", "dataset", "container_image", "package_lock", "code_commit"]
    label: str
    ref: str
    sha256: str | None = Field(None)


class RunRecordRerunsItem(Contract):
    execution_id: str
    run_number: int
    started_at: datetime


class RunRecordValue(Contract):
    """A named value of a run record (a seed, a package version), in the order the record lists them."""

    name: str = Field(description="e.g. 'data_loader'")
    label: str = Field(description="display name, e.g. 'data loader'")
    value: str


class RunRecordStartedBy(Contract):
    user_id: str
    name: str


class RunStep(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "node_id": "evaluate",
        "name": "Evaluate",
        "type": "evaluation",
        "status": "pending",
        "started_at": None,
        "ended_at": None,
        "progress": None,
        "message": None,
        "error": None,
        "settings": {},
        "outputs": {},
        "depends_on": ["train"],
        "epoch": None,
        "epochs_total": None,
        "eta_seconds": None,
        "memory_used_gb": None,
        "memory_reserved_gb": None,
    }
    node_id: str
    name: str
    type_: str = Field(description="JobType value", alias="type")
    status: Literal["pending", "running", "paused", "completed", "failed", "cancelled", "skipped"]
    started_at: datetime | None = Field(None)
    ended_at: datetime | None = Field(None)
    progress: float | None = Field(None, description="0..100")
    message: str | None = Field(None)
    error: str | None = Field(None)
    settings: dict[str, Any]
    outputs: dict[str, str]
    depends_on: list[str]
    epoch: int | None = Field(None)
    epochs_total: int | None = Field(None)
    eta_seconds: int | None = Field(None)
    memory_used_gb: float | None = Field(None)
    memory_reserved_gb: float | None = Field(None)


class StepResourceUsage(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "node_id": "train",
        "samples": [
            _gpu_sample(0, 1.2),
            _gpu_sample(20, 6.1),
            _gpu_sample(120, 9.8),
            _gpu_sample(300, 12.4),
            _gpu_sample(450, 14.9),
            _gpu_sample(470, 13.2),
            _gpu_sample(650, 16.8),
            _gpu_sample(880, 19.4),
            _gpu_sample(920, 17.6),
            _gpu_sample(1100, 21.3),
            _gpu_sample(1250, 23.2),
            _gpu_sample(1312, 24.0),
        ],
        "limits": {"gpu_memory_gb": 24.0, "ram_gb": 64.0},
        "markers": [
            {"step": 0, "label": "start"},
            {"step": 450, "label": "epoch 1"},
            {"step": 900, "label": "epoch 2"},
            {"step": 1312, "label": "step 412"},
        ],
        "steps_total": 1350,
    }
    node_id: str
    samples: list[StepResourceUsageSamplesItem]
    limits: StepResourceUsageLimits
    markers: list[StepResourceUsageMarkersItem] = Field(description="e.g. epoch boundaries, failure point")
    steps_total: int | None = Field(None, description="steps the step was set to run (the chart's x axis end)")


class StepResourceUsageLimits(Contract):
    gpu_memory_gb: float | None = Field(None)
    ram_gb: float | None = Field(None)


class StepResourceUsageMarkersItem(Contract):
    step: int
    label: str


class StepResourceUsageSamplesItem(Contract):
    t: datetime
    step: int | None = Field(None)
    gpu_memory_gb: float | None = Field(None)
    gpu_util: float | None = Field(None)
    cpu_percent: float | None = Field(None)
    ram_gb: float | None = Field(None)


class StorageConnection(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "conn_s3_raw",
        "provider_id": "s3",
        "uri": "s3://retina-raw",
        "access": "read_only",
        "status": "connected",
        "detail": None,
        "status_note": "read only",
    }
    id: str
    provider_id: str = Field(description="e.g. 's3', 'local'")
    uri: str = Field(description="e.g. 's3://retina-raw'")
    access: Literal["read_only", "read_write"]
    status: Literal["connected", "error"]
    detail: str | None = Field(None, description="error text")
    status_note: str | None = Field(None, description="What follows 'Connected ·' ('read only', 'local folder')")


class SuggestedFix(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "smaller_batch",
        "title": "Retry with batch 32",
        "description": "Estimated peak 13.1 GB.",
        "action": "rerun",
        "rerun": {
            "overrides": {"train": {"batch_size": 32}},
            "deterministic": False,
            "resume_from": None,
            "reuse_completed_steps": True,
        },
        "primary": True,
    }
    id: str
    title: str
    description: str
    action: Literal["rerun", "edit_recipe", "open_checkpoints"]
    rerun: RerunRequest | None = Field(None, description="body for POST .../rerun when action='rerun'")
    primary: bool = Field(description="shown as the header button")
    button_label: str | None = Field(None, description="the header button's text when primary ('Retry with Batch 32')")


class Sweep(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "sw_07",
        "name": "lr × batch × LoRA rank",
        "recipe_id": "rc_resnet18_ft",
        "status": "running",
        "strategy": "bayesian",
        "objective": {
            "metric": "val_accuracy",
            "direction": "maximize",
            "label": "val accuracy",
            "short_label": "Val acc",
            "metric_label": "accuracy",
        },
        "max_trials": 24,
        "parallel_trials": 3,
        "search_space": [
            {
                "key": "learning_rate",
                "label": "Learning rate",
                "short_label": "lr",
                "kind": "log_uniform",
                "low": 1e-05,
                "high": 0.003,
                "values": None,
            },
            {
                "key": "batch_size",
                "label": "Batch",
                "short_label": "batch",
                "kind": "choice",
                "low": None,
                "high": None,
                "values": [16, 32, 64],
            },
            {
                "key": "lora_r",
                "label": "LoRA rank",
                "short_label": "r",
                "kind": "choice",
                "low": None,
                "high": None,
                "values": [8, 16, 32],
            },
        ],
        "pruner": {"kind": "median", "warmup_epochs": 4},
        "trials_completed": 10,
        "trials_running": 3,
        "trials_pruned": 5,
        "trials_failed": 0,
        "best": {
            "trial_number": 14,
            "value": 0.912,
            "params": {"learning_rate": 0.0003, "batch_size": 32, "lora_r": 16},
        },
        "compute_hours": 6.1,
        "eta_seconds": 7200,
        "created_at": "2026-12-18T04:00:00Z",
        "table_trials": [14, 16, 12, 18, 8, 10],
    }
    id: str
    name: str
    recipe_id: str
    status: Literal["pending", "running", "paused", "completed", "stopped", "failed"]
    strategy: Literal["grid", "random", "bayesian"]
    objective: SweepObjective
    max_trials: int
    parallel_trials: int
    search_space: list[SweepParameter]
    pruner: SweepPruner
    trials_completed: int
    trials_running: int
    trials_pruned: int
    trials_failed: int
    best: SweepBest | None = Field(None)
    compute_hours: float
    eta_seconds: int | None = Field(None)
    created_at: datetime
    table_trials: list[int] | None = Field(
        None,
        description=(
            "trial numbers the overview's Trials table lists, in order: the best, the running ones and notable"
            " finished or pruned ones; null lists every trial by objective"
        ),
    )


class SweepBest(Contract):
    trial_number: int
    value: float
    params: dict[str, Any]


class SweepCreate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "lr × batch × LoRA rank",
        "recipe_id": "rc_resnet18_ft",
        "strategy": "bayesian",
        "objective": {"metric": "val_accuracy", "direction": "maximize"},
        "max_trials": 24,
        "parallel_trials": 3,
        "search_space": [
            {"key": "learning_rate", "label": "", "kind": "log_uniform", "low": 1e-05, "high": 0.003, "values": None}
        ],
        "pruner": {"kind": "median", "warmup_epochs": 4},
    }
    name: str
    recipe_id: str
    strategy: Literal["grid", "random", "bayesian"]
    objective: SweepCreateObjective
    max_trials: int
    parallel_trials: int
    search_space: list[SweepParameter] = Field(description="label ignored")
    pruner: SweepCreatePruner


class SweepCreateObjective(Contract):
    metric: str
    direction: Literal["maximize", "minimize"]


class SweepCreatePruner(Contract):
    kind: Literal["none", "median"]
    warmup_epochs: int


class SweepObjective(Contract):
    metric: str
    direction: Literal["maximize", "minimize"]
    label: str
    short_label: str | None = Field(None, description="Column heading of the objective in the trial table ('Val acc')")
    metric_label: str | None = Field(None, description="The metric without its split, for 'Best accuracy so far'")


class SweepParameter(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "key": "learning_rate",
        "label": "Learning rate",
        "kind": "log_uniform",
        "low": 1e-05,
        "high": 0.003,
        "values": None,
    }
    key: str = Field(description="training catalog field key")
    label: str
    short_label: str | None = Field(None, description="Short name in a parameter summary ('lr 3e-4 · batch 32 · r 16')")
    kind: Literal["choice", "uniform", "log_uniform", "int_uniform"]
    low: float | None = Field(None)
    high: float | None = Field(None)
    values: list[Any] | None = Field(None)


class SweepPruner(Contract):
    kind: Literal["none", "median"]
    warmup_epochs: int


class SweepTrial(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "number": 14,
        "status": "completed",
        "params": {"learning_rate": 0.0003, "batch_size": 32, "lora_r": 16},
        "epochs_completed": 12,
        "epochs_total": 12,
        "objective_value": 0.912,
        "execution_id": "3d1f...",
        "started_at": "2026-12-18T06:10:00Z",
        "ended_at": "2026-12-18T06:31:00Z",
    }
    number: int
    status: Literal["queued", "running", "completed", "pruned", "failed"]
    params: dict[str, Any]
    epochs_completed: int
    epochs_total: int
    objective_value: float | None = Field(None)
    execution_id: str | None = Field(None)
    started_at: datetime | None = Field(None)
    ended_at: datetime | None = Field(None)


Annotation.model_rebuild()
AnnotationBoxesItem.model_rebuild()
AnnotationCreate.model_rebuild()
AnnotationCreateBoxesItem.model_rebuild()
Checkpoint.model_rebuild()
CheckpointList.model_rebuild()
CheckpointListRetention.model_rebuild()
CheckpointPromoteRequest.model_rebuild()
CheckpointPromoteTarget.model_rebuild()
CheckpointRetentionPolicy.model_rebuild()
ClassCount.model_rebuild()
DataSourceProvider.model_rebuild()
DataSourceProviderSortOptionsItem.model_rebuild()
DatasetProducer.model_rebuild()
DatasetQualityCheck.model_rebuild()
DatasetSampleRef.model_rebuild()
DatasetSplits.model_rebuild()
DatasetStatistics.model_rebuild()
DatasetSummary.model_rebuild()
DatasetVersion.model_rebuild()
DatasetVersionDiff.model_rebuild()
DatasetVersionDiffSchemaChangesItem.model_rebuild()
ExecutionAccepted.model_rebuild()
FailureAnalysis.model_rebuild()
FailureAnalysisFailedAt.model_rebuild()
FailureRun.model_rebuild()
FailureRunStep.model_rebuild()
FailureAnalysisMachineItem.model_rebuild()
FederatedContribution.model_rebuild()
FederatedJob.model_rebuild()
FederatedOptions.model_rebuild()
FederatedOptionsAggregationItem.model_rebuild()
FederatedOptionsLimits.model_rebuild()
FederatedOptionsPrivacyTogglesItem.model_rebuild()
FederatedRound.model_rebuild()
FederatedSettings.model_rebuild()
FederatedSettingsDifferentialPrivacy.model_rebuild()
FederatedSite.model_rebuild()
Histogram.model_rebuild()
HistogramBinsItem.model_rebuild()
HubFilter.model_rebuild()
HubImportRequest.model_rebuild()
HubItemDetails.model_rebuild()
HubItemDetailsColumnsItem.model_rebuild()
HubItemDetailsConfigsItem.model_rebuild()
HubItemDetailsConfigsItemSplitsItem.model_rebuild()
HubSearchPage.model_rebuild()
HubSearchResult.model_rebuild()
HubSearchResultAssessment.model_rebuild()
HubSearchResultImported.model_rebuild()
ImageStats.model_rebuild()
LabelingDisagreement.model_rebuild()
LabelingDisagreementLabelsItem.model_rebuild()
LabelingItem.model_rebuild()
LabelingItemSuggestion.model_rebuild()
LabelingItemSuggestionScoresItem.model_rebuild()
LabelingQueueItem.model_rebuild()
LabelingSaveVersionRequest.model_rebuild()
LabelingTask.model_rebuild()
LabelingTaskAgreement.model_rebuild()
LabelingTaskClassesItem.model_rebuild()
LabelingTaskCreate.model_rebuild()
LabelingTaskExportFormatsItem.model_rebuild()
LabelingTaskLabelersItem.model_rebuild()
Recipe.model_rebuild()
RecipeEstimate.model_rebuild()
RecipeEstimateCost.model_rebuild()
RecipeEstimateMemoryBreakdownGb.model_rebuild()
RecipeEstimateParameters.model_rebuild()
RecipeEstimateRequest.model_rebuild()
RecipeEstimateSuggestionsItem.model_rebuild()
RecipeEstimateThroughput.model_rebuild()
RecipeFit.model_rebuild()
RecipeFormField.model_rebuild()
RecipeFormOption.model_rebuild()
RecipeFormSection.model_rebuild()
RecipeRunRequest.model_rebuild()
RecipeSummary.model_rebuild()
RecipeWrite.model_rebuild()
ReproducibilityCheck.model_rebuild()
RerunRequest.model_rebuild()
RerunRequestResumeFrom.model_rebuild()
RunComparison.model_rebuild()
RunComparisonMetricsItem.model_rebuild()
RunDetail.model_rebuild()
RunDetailOrigin.model_rebuild()
RunDetailStartedBy.model_rebuild()
RunRecord.model_rebuild()
RunRecordInputsItem.model_rebuild()
RunRecordRerunsItem.model_rebuild()
RunRecordStartedBy.model_rebuild()
RunStep.model_rebuild()
StepResourceUsage.model_rebuild()
StepResourceUsageLimits.model_rebuild()
StepResourceUsageMarkersItem.model_rebuild()
StepResourceUsageSamplesItem.model_rebuild()
StorageConnection.model_rebuild()
SuggestedFix.model_rebuild()
Sweep.model_rebuild()
SweepBest.model_rebuild()
SweepCreate.model_rebuild()
SweepCreateObjective.model_rebuild()
SweepCreatePruner.model_rebuild()
SweepObjective.model_rebuild()
SweepParameter.model_rebuild()
SweepPruner.model_rebuild()
SweepTrial.model_rebuild()


def _trial(number: int, status: str, lr: float, batch: int, rank: int, epochs: int, value: float) -> dict[str, Any]:
    """One trial of the sweep example (GET /sweeps/{sweep_id}/trials)."""
    return {
        "number": number,
        "status": status,
        "params": {"learning_rate": lr, "batch_size": batch, "lora_r": rank},
        "epochs_completed": epochs,
        "epochs_total": 12,
        "objective_value": value,
        "execution_id": f"tr{number:02d}-run",
        "started_at": None,
        "ended_at": None,
    }


# The sweep's eighteen trials so far: the scatter, the best-so-far curve and the trial table.
SWEEP_TRIALS_EXAMPLE = [
    _trial(1, "pruned", 0.001, 16, 8, 4, 0.78),
    _trial(2, "completed", 0.0001, 32, 16, 12, 0.81),
    _trial(3, "completed", 0.0005, 64, 32, 12, 0.84),
    _trial(4, "pruned", 3e-05, 16, 8, 4, 0.74),
    _trial(5, "completed", 0.0002, 32, 16, 12, 0.87),
    _trial(6, "pruned", 0.0008, 64, 32, 4, 0.8),
    _trial(7, "pruned", 0.0001, 64, 8, 4, 0.83),
    _trial(8, "completed", 0.0004, 16, 16, 12, 0.88),
    _trial(9, "completed", 6e-05, 32, 32, 12, 0.79),
    _trial(10, "pruned", 0.002, 32, 8, 4, 0.71),
    _trial(11, "completed", 0.0003, 64, 16, 12, 0.89),
    _trial(12, "completed", 0.00025, 16, 32, 12, 0.9),
    _trial(13, "completed", 0.00015, 32, 8, 12, 0.88),
    _trial(14, "completed", 0.0003, 32, 16, 12, 0.912),
    _trial(15, "completed", 0.0005, 32, 32, 12, 0.89),
    _trial(16, "running", 0.00035, 32, 8, 11, 0.905),
    _trial(17, "running", 0.0002, 64, 16, 8, 0.886),
    _trial(18, "running", 0.0004, 32, 32, 9, 0.9),
]


def _provider(pid: str, name: str, badge: str, color: str, kind: str, status: str) -> dict[str, Any]:
    hub = kind == "hub"
    return {
        "id": pid,
        "name": name,
        "badge": badge,
        "badge_color": color,
        "kind": kind,
        "status": status,
        "note": None,
        "result_types": ["datasets", "models"] if hub else [],
        "sort_options": [
            {"value": "downloads", "label": "Most downloaded"},
            {"value": "updated", "label": "Recently updated"},
        ]
        if hub
        else [],
    }


# Public hubs and storage kinds (GET /data-sources/providers).
DATA_SOURCE_PROVIDERS_EXAMPLE = [
    _provider("huggingface", "Hugging Face Hub", "HF", "#E0A100", "hub", "available"),
    _provider("kaggle", "Kaggle", "Kg", "#20BEFF", "hub", "coming_soon"),
    _provider("zenodo", "Zenodo", "Zn", "#636366", "hub", "plugin"),
    _provider("s3", "Amazon S3", "S3", "#E07A00", "storage", "available"),
    _provider("local", "Local folder", "Lo", "#636366", "storage", "available"),
    _provider("gcs", "Google Cloud Storage", "GC", "#4285F4", "storage", "coming_soon"),
]

# The project's storage connections (GET /data-sources/connections).
STORAGE_CONNECTIONS_EXAMPLE = [
    {
        "id": "conn_s3_raw",
        "provider_id": "s3",
        "uri": "s3://retina-raw",
        "access": "read_only",
        "status": "connected",
        "detail": None,
        "status_note": "read only",
    },
    {
        "id": "conn_local_fundus",
        "provider_id": "local",
        "uri": "~/data/fundus",
        "access": "read_write",
        "status": "connected",
        "detail": None,
        "status_note": "local folder",
    },
]


def _chip(fid: str, label: str, group: str, suggested: bool) -> dict[str, Any]:
    return {"id": fid, "label": label, "group": group, "suggested": suggested}


# Filter chips for 'diabetic retinopathy' (GET /data-sources/{provider_id}/filters).
HUB_FILTERS_EXAMPLE = [
    _chip("task_categories:image-classification", "Image classification", "Task", True),
    _chip("domain:medical", "Medical", "Domain", True),
    _chip("size:<5GB", "< 5 GB", "Size", False),
    _chip("license:open", "Open licence", "License", False),
    _chip("splits:test", "Has test split", "Splits", False),
]


def _hit(ref: str, text: str, downloads: int | None, size: int, lic: str, level: str, note: str) -> dict[str, Any]:
    return {
        "ref": ref,
        "description": text,
        "downloads": downloads,
        "size_bytes": size,
        "license": lic,
        "assessment": {"level": level, "text": note},
        "imported": None,
    }


_GB = 1024**3


def _check(
    cid: str, title: str, method: str, status: str, count: int, value_label: str | None = None
) -> dict[str, Any]:
    """One quality check of the example dataset version."""
    return {
        "id": cid,
        "title": title,
        "method": method,
        "status": status,
        "count": count,
        "summary": f"{value_label or count} {title.lower()}",
        "has_items": count > 0,
        "value_label": value_label,
    }


# The quality checks of fundus-2025-clean v3 (GET /datasets/{id}/quality).
DATASET_QUALITY_EXAMPLE = [
    _check("unreadable", "Corrupt or unreadable files", "every file decoded", "good", 0),
    _check("near_duplicates", "Near-duplicates", "perceptual hash distance ≤ 4", "review", 41),
    _check("label_noise", "Label noise estimate", "confident learning, 5-fold", "review", 261, "3.1%"),
    _check("leakage", "Leakage train ↔ test", "near-duplicate and patient-id checks", "good", 0),
    _check("missing_labels", "Missing labels", "labels.csv covers every image", "good", 0),
]


def _version(version: str, day: int, count: int, note: str, parent: str | None) -> dict[str, Any]:
    """One version of the example dataset."""
    return {
        "version": version,
        "created_at": f"2026-12-{day:02d}T09:12:00Z",
        "item_count": count,
        "note": note,
        "is_current": parent == "v2",
        "produced_by": None if parent is None else DatasetSummary.EXAMPLE["produced_by"],
        "sha256": "c07e5a12b4d9...",
        "parent_version": parent,
    }


# Newest first (GET /datasets/{id}/versions).
DATASET_VERSIONS_EXAMPLE = [
    _version("v3", 14, 8412, "current", "v2"),
    _version("v2", 9, 7244, "bad files removed", "v1"),
    _version("v1", 2, 7244, "raw import", None),
]


# The Datasets screen's dataset: an uploaded image folder with three versions. These are the default examples of
# GET /datasets/{id}, /statistics, /quality and /versions; the explorer's dataset (ds_8f21) keeps the models' examples.
_FUNDUS_DAY = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)
DATASETS_SUMMARY_EXAMPLE = {
    "id": "ds_2c7e",
    "name": "fundus",
    "path": "/app/var/data/uploads/ds_2c7e/fundus",
    "kind": "image_folder",
    "size_bytes": int(8.2 * _GB),
    "files": 35126,
    "created_at": _FUNDUS_DAY.timestamp(),
    "project_id": "retina",
    "modality": "image",
    "item_count": 35126,
    "class_count": 5,
    "class_noun": "classes",
    "current_version": "v3",
    "produced_by": None,
    "used_by_runs": 9,
}
_FUNDUS_CLASSES = [("No DR", 25810), ("Mild", 2443), ("Moderate", 5292), ("Severe", 873), ("Proliferative", 708)]
DATASETS_STATISTICS_EXAMPLE = {
    **DatasetStatistics.EXAMPLE,
    "classes": [{"name": n, "count": c, "share": round(c / 35126, 3)} for n, c in _FUNDUS_CLASSES],
    "imbalance_ratio": 36.5,
    "balance_note": None,
    "warnings": ["Imbalanced: “No DR” is 73%. Consider class weights or resampling."],
    "splits": {
        "items": [
            {"name": "train", "count": 28100, "share": 0.8},
            {"name": "validation", "count": 3513, "share": 0.1},
            {"name": "test", "count": 3513, "share": 0.1},
        ],
        "strategy": "Stratified by class · grouped by patient, so one patient's two eyes never cross splits.",
    },
}
DATASETS_QUALITY_EXAMPLE = [
    {
        **_check("leakage", "No train/test leakage", "perceptual hash", "good", 0),
        "summary": "No train/test leakage (perceptual hash)",
    },
    {
        **_check("labels", "Labels", "every label in the class list", "good", 0),
        "summary": "All labels in the 5 known classes",
    },
    _check("near_duplicates", "Near-duplicates", "perceptual hash distance ≤ 4", "review", 14),
    {
        **_check("unreadable", "Unreadable files", "every file decoded", "failed", 3),
        "summary": "3 unreadable files skipped",
    },
]
DATASETS_VERSIONS_EXAMPLE = [
    {**_version("v3", 12, 35126, "current", "v2"), "is_current": True},
    {**_version("v2", 10, 35129, "bad files removed", "v1"), "is_current": False},
    _version("v1", 9, 35140, "raw import", None),
]


# The first page of results for 'diabetic retinopathy' (GET /data-sources/{provider_id}/search).
HUB_SEARCH_EXAMPLE = {
    "query": "diabetic retinopathy",
    "items": [
        _hit(
            "eye-research/aptos-2019-blindness",
            "APTOS fundus photographs graded 0–4 for diabetic retinopathy.",
            48200,
            int(9.5 * _GB),
            "CC BY 4.0",
            "good",
            "Same 5 grades as this project",
        ),
        _hit(
            "retina-lab/messidor-2",
            "1,748 images with DR grades and macular edema labels.",
            12900,
            int(2.1 * _GB),
            "Research only",
            "warning",
            "Licence limits commercial use",
        ),
        _hit(
            "opthal/eyepacs-subset-10k",
            "10,000 graded images, train and test splits.",
            9100,
            int(3.4 * _GB),
            "CC BY-NC 4.0",
            "warning",
            "Non-commercial",
        ),
        _hit(
            "clinic-ai/idrid",
            "Grades plus lesion segmentation masks.",
            6400,
            int(0.9 * _GB),
            "CC BY 4.0",
            "neutral",
            "Extra masks ignored",
        ),
        _hit(
            "vision-hub/dr-synthetic-50k",
            "GAN-generated fundus images with grades.",
            2200,
            int(6.8 * _GB),
            "MIT",
            "warning",
            "Synthetic data",
        ),
        {
            **_hit(
                "fundus-2025 (this project)",
                "Already imported as fundus-2025 v1.",
                None,
                int(4.1 * _GB),
                "Private",
                "good",
                "Imported 2 Dec",
            ),
            "imported": {"dataset_id": "ds_8f21", "version": "v1", "imported_at": "2026-12-02T10:00:00Z"},
        },
    ],
    "next_cursor": "p2",
    "total": 23,
}

planned(
    router,
    "GET",
    "/datasets/{dataset_id}",
    screen="Datasets",
    summary="One dataset with its version and item/class counts (extends the existing Dataset model; the list endpoint returns the same extended model)",
    response=DatasetSummary,
    example=DATASETS_SUMMARY_EXAMPLE,
    examples={"ds_8f21": DatasetSummary.EXAMPLE},
)
planned(
    router,
    "GET",
    "/datasets/{dataset_id}/statistics",
    screen="Datasets",
    summary="Class balance, splits, image-size and brightness summaries of one version",
    response=DatasetStatistics,
    example=DATASETS_STATISTICS_EXAMPLE,
    examples={"ds_8f21": DatasetStatistics.EXAMPLE},
    query={"version": "str - version id; default the current version"},
)
planned(
    router,
    "GET",
    "/datasets/{dataset_id}/quality",
    screen="Datasets",
    summary="Quality checks of one version (leakage, unknown labels, near-duplicates, unreadable files, label noise, missing labels)",
    response=list[DatasetQualityCheck],
    example=DATASETS_QUALITY_EXAMPLE,
    examples={"ds_8f21": DATASET_QUALITY_EXAMPLE},
    query={"version": "str - version id; default current"},
)
planned(
    router,
    "GET",
    "/datasets/{dataset_id}/quality/{check_id}/items",
    screen="Datasets",
    summary="The samples behind a check ('Review' near-duplicates, 'Show' unreadable files)",
    response=Page[DatasetSampleRef],
    query={"version": "str - version id", "limit": "int - page size, default 50", "cursor": "str - opaque"},
)
planned(
    router,
    "GET",
    "/datasets/{dataset_id}/versions",
    screen="Datasets",
    summary="Versions of a dataset, newest first (version picker 'v3 (current)')",
    response=list[DatasetVersion],
    example=DATASETS_VERSIONS_EXAMPLE,
    examples={"ds_8f21": DATASET_VERSIONS_EXAMPLE},
)
planned(
    router,
    "GET",
    "/datasets/{dataset_id}/samples",
    screen="DatasetExplorer",
    summary="Samples tab: paged items of a version, filterable by label",
    response=Page[DatasetSampleRef],
    query={"version": "str", "label": "str - class name filter", "limit": "int - default 60", "cursor": "str"},
)
planned(
    router,
    "GET",
    "/datasets/{dataset_id}/samples/{sample_id}/content",
    screen="DatasetExplorer",
    summary="Bytes of one sample (image), with an optional thumbnail size",
    query={"version": "str", "thumb": "int - longest side in px; omit for the original"},
)
planned(
    router,
    "GET",
    "/datasets/{dataset_id}/versions/{version}/diff",
    screen="DatasetExplorer",
    summary="Rows added/removed and schema changes against another version ('+1,204 rows −36 rows schema: + camera')",
    response=DatasetVersionDiff,
    query={"against": "str - version id; default the parent version"},
)
planned(
    router,
    "GET",
    "/data-sources/providers",
    screen="DataSources",
    summary="Public hubs and storage kinds with their availability (Hugging Face on, Kaggle coming soon, Zenodo plugin, S3, local folder, GCS coming soon)",
    response=list[DataSourceProvider],
    example=DATA_SOURCE_PROVIDERS_EXAMPLE,
)
planned(
    router,
    "GET",
    "/data-sources/connections",
    screen="DataSources",
    summary="Storage connections of the current project (s3://retina-raw read only, ~/data/fundus local)",
    response=list[StorageConnection],
    example=STORAGE_CONNECTIONS_EXAMPLE,
)
planned(
    router,
    "GET",
    "/data-sources/{provider_id}/filters",
    screen="DataSources",
    summary="Suggested filter chips (task, domain, license) for a search, marked suggested from the project's task",
    response=list[HubFilter],
    query={"q": "str - search text", "type": "Literal['datasets','models']"},
    example=HUB_FILTERS_EXAMPLE,
)
planned(
    router,
    "GET",
    "/data-sources/{provider_id}/search",
    screen="DataSources",
    summary="Search results with downloads, size, license and a fit assessment",
    response=HubSearchPage,
    query={
        "q": "str",
        "type": "Literal['datasets','models'] - default datasets",
        "sort": "str - one of the provider's sort_options values",
        "filters": "str - comma-separated HubFilter ids",
        "limit": "int - default 20",
        "cursor": "str",
    },
    example=HUB_SEARCH_EXAMPLE,
)
planned(
    router,
    "GET",
    "/data-sources/{provider_id}/details",
    screen="DataSources",
    summary="Configs, splits, columns and file size of one result, for the Import… dialog",
    response=HubItemDetails,
    query={"ref": "str - e.g. 'eye-research/aptos-2019-blindness'"},
)
planned(
    router,
    "POST",
    "/data-sources/{provider_id}/imports",
    screen="DataSources",
    summary="Import a hub item as a new dataset, or as a new version of an existing one",
    response=JobAccepted,
    request=HubImportRequest,
    status_code=202,
)
planned(
    router,
    "GET",
    "/labeling-tasks",
    screen="Labeling",
    summary="Labeling tasks of the current project",
    response=list[LabelingTask],
)
planned(
    router,
    "POST",
    "/labeling-tasks",
    screen="Labeling",
    summary="Create a task on a dataset version with a label schema",
    response=LabelingTask,
    request=LabelingTaskCreate,
    status_code=201,
)
planned(
    router,
    "GET",
    "/labeling-tasks/{task_id}",
    screen="Labeling",
    summary="Header, class keys, progress, labelers, agreement and disagreement count",
    response=LabelingTask,
)
planned(
    router,
    "GET",
    "/labeling-tasks/{task_id}/queue",
    screen="Labeling",
    summary="Next items in queue order around the current one (thumbnail strip, '1,241 of 2,000')",
    response=Page[LabelingQueueItem],
    query={"limit": "int - default 10", "cursor": "str"},
    example=LABELING_QUEUE_EXAMPLE,
)
planned(
    router,
    "GET",
    "/labeling-tasks/{task_id}/items/{item_id}",
    screen="Labeling",
    summary="One item with metadata, model suggestion and existing annotations",
    response=LabelingItem,
)
planned(
    router,
    "POST",
    "/labeling-tasks/{task_id}/items/{item_id}/annotations",
    screen="Labeling",
    summary="Submit the current user's label and boxes for an item",
    response=Annotation,
    request=AnnotationCreate,
    status_code=201,
)
planned(
    router,
    "DELETE",
    "/labeling-tasks/{task_id}/annotations/{annotation_id}",
    screen="Labeling",
    summary="Undo (⌘Z) the user's last annotation",
    status_code=204,
)
planned(
    router,
    "POST",
    "/labeling-tasks/{task_id}/items/{item_id}/skip",
    screen="Labeling",
    summary="Skip an item for the current user",
    status_code=204,
)
planned(
    router,
    "GET",
    "/labeling-tasks/{task_id}/disagreements",
    screen="Labeling",
    summary="Items where labelers disagree ('Disagreements to review 17')",
    response=Page[LabelingDisagreement],
    query={"limit": "int", "cursor": "str"},
)
planned(
    router,
    "GET",
    "/labeling-tasks/{task_id}/export",
    screen="Labeling",
    summary="Download annotations in an external format ('Export to Label Studio…')",
    query={"format": "Literal['label_studio','csv','coco'] - allowed values listed in LabelingTask.export_formats"},
)
planned(
    router,
    "POST",
    "/labeling-tasks/{task_id}/dataset-versions",
    screen="Labeling",
    summary="Save the labelled items as a new version of the source dataset",
    response=JobAccepted,
    request=LabelingSaveVersionRequest,
    status_code=202,
)
planned(
    router,
    "GET",
    "/recipes",
    screen="TrainingRecipe",
    summary="Saved recipes of the current project",
    response=list[RecipeSummary],
)
planned(
    router,
    "POST",
    "/recipes",
    screen="TrainingRecipe",
    summary="Create a recipe",
    response=Recipe,
    request=RecipeWrite,
    status_code=201,
)
planned(
    router,
    "GET",
    "/recipes/{recipe_id}",
    screen="TrainingRecipe",
    summary="Recipe with settings, YAML text, bindings and edits since last run",
    response=Recipe,
)
planned(
    router,
    "PUT",
    "/recipes/{recipe_id}",
    screen="TrainingRecipe",
    summary="Save (from the form: settings; from the YAML tab: yaml). Creates a new revision",
    response=Recipe,
    request=RecipeWrite,
)
planned(
    router,
    "GET",
    "/recipes/{recipe_id}/form",
    screen="TrainingRecipe",
    summary="The editor's form: the training settings grouped in sections, with controls, options and hints for this recipe",
    response=list[RecipeFormSection],
    example=RECIPE_FORM_EXAMPLE,
)
planned(
    router,
    "POST",
    "/recipes/{recipe_id}/estimate",
    screen="TrainingRecipe",
    summary="Estimate from a dry-run batch: peak memory breakdown, time, throughput, cost, parameters, LR schedule curve, which compute targets fit",
    response=RecipeEstimate,
    request=RecipeEstimateRequest,
)
planned(
    router,
    "POST",
    "/recipes/{recipe_id}/run",
    screen="TrainingRecipe",
    summary="Run ▸: start a training pipeline from the recipe's current revision",
    response=ExecutionAccepted,
    request=RecipeRunRequest,
    status_code=202,
)
planned(
    router,
    "GET",
    "/pipelines/executions/{execution_id}",
    screen="Runs",
    summary="One run's snapshot (same shape as an /executions list entry) with run number, starter, previous run and per-step ETA and memory",
    response=RunDetail,
)
planned(
    router,
    "GET",
    "/sweeps",
    screen="Sweeps",
    summary="Sweeps of the current project",
    response=list[Sweep],
)
planned(
    router,
    "POST",
    "/sweeps",
    screen="Sweeps",
    summary="Create and start a sweep over a recipe",
    response=Sweep,
    request=SweepCreate,
    status_code=201,
)
planned(
    router,
    "GET",
    "/sweeps/{sweep_id}",
    screen="Sweeps",
    summary="Header and summary tiles",
    response=Sweep,
)
planned(
    router,
    "GET",
    "/sweeps/{sweep_id}/trials",
    screen="Sweeps",
    summary="All trials (table, scatter plot and best-so-far curve)",
    response=list[SweepTrial],
    example=SWEEP_TRIALS_EXAMPLE,
)
planned(
    router,
    "POST",
    "/sweeps/{sweep_id}/{action}",
    screen="Sweeps",
    summary="Pause, resume or stop the sweep (action: pause|resume|stop)",
    response=Sweep,
)
planned(
    router,
    "POST",
    "/sweeps/{sweep_id}/train-best",
    screen="Sweeps",
    summary="'Train Best Config': run the recipe with the best trial's params (full epochs, no pruning)",
    response=ExecutionAccepted,
    status_code=202,
)
planned(
    router,
    "GET",
    "/pipelines/executions/{execution_id}/checkpoints",
    screen="Checkpoints",
    summary=(
        "All checkpoints of a run's training step with metrics, size, state and the retention summary;"
        " execution_id 'latest' means the project's most recent run with a training step (the sidebar's Checkpoints)"
    ),
    response=CheckpointList,
    query={"node_id": "str - training step; default the run's only training step"},
)
planned(
    router,
    "PUT",
    "/checkpoints/retention",
    screen="Checkpoints",
    summary="'Retention…': the project's default checkpoint retention policy",
    response=CheckpointRetentionPolicy,
    request=CheckpointRetentionPolicy,
)
planned(
    router,
    "GET",
    "/checkpoints/retention",
    screen="Checkpoints",
    summary="Current project policy and quota",
    response=CheckpointRetentionPolicy,
)
planned(
    router,
    "POST",
    "/pipelines/executions/{execution_id}/checkpoints/{checkpoint_id}/promote",
    screen="Checkpoints",
    summary="'Promote to model': register a checkpoint as a new model version with this run as lineage",
    response=ModelVersionSummary,
    request=CheckpointPromoteRequest,
    status_code=201,
)
planned(
    router,
    "GET",
    "/pipelines/executions/{execution_id}/record",
    screen="Lineage",
    summary="Reproducibility record of a run with checks and earlier re-runs",
    response=RunRecord,
)
planned(
    router,
    "GET",
    "/pipelines/executions/{execution_id}/compare",
    screen="Lineage",
    summary="Final metrics of this run against another (re-run diff table and tolerance verdict)",
    response=RunComparison,
    query={"other": "str - execution id", "tolerance": "float - default 0.005"},
)
planned(
    router,
    "GET",
    "/pipelines/executions/{execution_id}/audit-bundle",
    screen="Lineage",
    summary="'Export Audit Bundle…': zip of run record, lineage graph, logs, metrics and hashes (no weights by default)",
    query={"include_artifacts": "bool - also include model files (size-capped like artifact downloads)"},
)
planned(
    router,
    "GET",
    "/pipelines/executions/{execution_id}/failure",
    screen="FailedRun",
    summary="Failure analysis of the run's first failed step (as the per-step route), for a link to a failed run",
    response=FailureAnalysis,
)
planned(
    router,
    "GET",
    "/pipelines/executions/{execution_id}/nodes/{node_id}/failure",
    screen="FailedRun",
    summary="Failure analysis of a failed step: error, likely cause, where it failed, log excerpt, machine snapshot, suggested fixes",
    response=FailureAnalysis,
)
planned(
    router,
    "GET",
    "/pipelines/executions/{execution_id}/nodes/{node_id}/resources",
    screen="FailedRun",
    summary="Resource samples of a step over time (GPU memory chart with the device limit)",
    response=StepResourceUsage,
)
planned(
    router,
    "GET",
    "/federated/options",
    screen="Federated",
    summary="Aggregation methods, limits, defaults and privacy options for the settings panel (backend-driven form)",
    response=FederatedOptions,
)
planned(
    router,
    "GET",
    "/federated-jobs",
    screen="Federated",
    summary="Federated jobs of the current project",
    response=list[FederatedJob],
)
planned(
    router,
    "GET",
    "/federated-jobs/{job_id}",
    screen="Federated",
    summary="Header, sites with status, settings and privacy budget spent",
    response=FederatedJob,
)
planned(
    router,
    "GET",
    "/federated-jobs/{job_id}/rounds",
    screen="Federated",
    summary="Global model accuracy by round",
    response=list[FederatedRound],
    example=FEDERATED_ROUNDS_EXAMPLE,
)
planned(
    router,
    "GET",
    "/federated-jobs/{job_id}/rounds/{round}/contributions",
    screen="Federated",
    summary="Per-site contribution table for a round",
    response=list[FederatedContribution],
    example=FEDERATED_CONTRIBUTIONS_EXAMPLE,
)
planned(
    router,
    "PATCH",
    "/federated-jobs/{job_id}/settings",
    screen="Federated",
    summary="Change federated settings (aggregation, rounds, client fraction, local epochs, secure aggregation, differential privacy)",
    response=FederatedJob,
    request=FederatedSettings,
)
planned(
    router,
    "POST",
    "/federated-jobs/{job_id}/{action}",
    screen="Federated",
    summary="Pause, resume or stop (action: pause|resume|stop)",
    response=FederatedJob,
)
