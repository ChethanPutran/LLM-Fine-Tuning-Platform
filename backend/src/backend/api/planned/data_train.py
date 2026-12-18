"""Planned contracts: data train screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import Contract, Page, planned
from backend.api.planned.common import JobAccepted, ModelVersionSummary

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


class CheckpointList(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "execution_id": "9a5e...",
        "run_number": 11,
        "node_id": "train",
        "summary": "completed · 20 epochs · early stopping did not trigger",
        "metric": "val_accuracy",
        "best_checkpoint_id": "ck_e17",
        "items": [
            {
                "id": "ck_e17",
                "epoch": 17,
                "step": 3519,
                "metrics": {"val_accuracy": 0.912, "val_loss": 0.46},
                "size_bytes": 294649856,
                "state": "kept",
                "is_best": True,
                "is_last": False,
                "uri": "/app/var/models/run-11/checkpoints/epoch-17",
                "created_at": "2026-12-14T11:02:00Z",
            },
            {
                "id": "ck_e14",
                "epoch": 14,
                "step": 2898,
                "metrics": {"val_accuracy": 0.897, "val_loss": 0.479},
                "size_bytes": None,
                "state": "pruned",
                "is_best": False,
                "is_last": False,
                "uri": None,
                "created_at": "2026-12-14T10:51:00Z",
            },
        ],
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
        },
        "storage_used_bytes": 1181116006,
        "project_quota_bytes": 5368709120,
        "project_used_bytes": 1181116006,
    }
    execution_id: str
    run_number: int
    node_id: str
    summary: str = Field(description="e.g. 'completed · 20 epochs · early stopping did not trigger'")
    metric: str = Field(description="metric used for best, e.g. 'val_accuracy'")
    best_checkpoint_id: str | None = Field(None)
    items: list[Checkpoint] = Field(description="every epoch/save point, kept and pruned")
    retention: CheckpointListRetention
    storage_used_bytes: int
    project_quota_bytes: int | None = Field(None)
    project_used_bytes: int


class CheckpointListRetention(Contract):
    policy: CheckpointRetentionPolicy
    kept: int
    kept_bytes: int
    pruned: int
    freed_bytes: int
    typical_size_bytes: int | None = Field(None)
    includes: list[Literal["weights", "optimizer", "rng", "scheduler"]]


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


class DataSourceProvider(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "huggingface",
        "name": "Hugging Face Hub",
        "badge": "HF",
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


class DatasetStatistics(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "version": "v3",
        "state": "ready",
        "error": None,
        "classes": [
            {"name": "No DR", "count": 25810, "share": 0.735},
            {"name": "Mild", "count": 2443, "share": 0.07},
            {"name": "Moderate", "count": 5292, "share": 0.151},
            {"name": "Severe", "count": 873, "share": 0.025},
            {"name": "Proliferative", "count": 708, "share": 0.02},
        ],
        "imbalance_ratio": 36.5,
        "warnings": ['Imbalanced: "No DR" is 73%. Consider class weights or resampling.'],
        "splits": {
            "items": [
                {"name": "train", "count": 28100, "share": 0.8},
                {"name": "validation", "count": 3513, "share": 0.1},
                {"name": "test", "count": 3513, "share": 0.1},
            ],
            "strategy": "Stratified by class · grouped by patient_id",
        },
        "image": {"median_width": 2592, "median_height": 1944, "min_width": 433, "min_height": 289, "channels": "RGB"},
        "histograms": [
            {
                "id": "longest_side",
                "title": "Image size",
                "unit": "px",
                "note": "longest side, px",
                "bins": [{"lo": 400, "hi": 625, "count": 40}, {"lo": 625, "hi": 850, "count": 220}],
            }
        ],
    }
    version: str
    state: Literal["ready", "computing", "failed"]
    error: str | None = Field(None)
    classes: list[ClassCount] = Field(description="empty for unlabelled data")
    imbalance_ratio: float | None = Field(None, description="largest / smallest class")
    warnings: list[str] = Field(
        description="e.g. 'Imbalanced: \"No DR\" is 73%. Consider class weights or resampling.'"
    )
    splits: DatasetSplits | None = Field(None)
    image: ImageStats | None = Field(None, description="only for image data")
    histograms: list[Histogram]


class DatasetSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "ds_8f21",
        "name": "fundus",
        "path": "/app/var/data/datasets/ds_8f21/fundus",
        "kind": "image_folder",
        "size_bytes": 8804682137,
        "files": 35126,
        "created_at": 1765526400.0,
        "project_id": "retina",
        "modality": "image",
        "item_count": 35126,
        "class_count": 5,
        "current_version": "v3",
        "produced_by": None,
    }
    id: str
    name: str
    path: str = Field(description="server path a stage reads")
    kind: Literal["table", "text", "image_folder", "folder", "file"]
    size_bytes: int
    files: int
    created_at: float = Field(description="epoch seconds (existing field)")
    project_id: str
    modality: Literal["image", "text", "table", "other"] | None = Field(None)
    item_count: int | None = Field(None, description="images or rows")
    class_count: int | None = Field(None)
    current_version: str | None = Field(None, description="version id, e.g. 'v3'")
    produced_by: DatasetProducer | None = Field(None, description="null for uploads")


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


class FailureAnalysis(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "node_id": "train",
        "error_type": "torch.OutOfMemoryError",
        "title": "CUDA out of memory: tried to allocate 2.1 GiB",
        "message": "CUDA out of memory. Tried to allocate 2.10 GiB; 1.12 GiB free",
        "explanation": "Batch 64 with 12 attention heads needs about 25.6 GB at its peak, more than the 24 GB on this GPU.",
        "failed_at": {"epoch": 3, "step": 412, "elapsed_seconds": 192},
        "log_excerpt": [
            {
                "line": 3127,
                "timestamp": "2026-12-13T21:07:12.004Z",
                "level": "error",
                "node_id": "train",
                "message": "torch.OutOfMemoryError: CUDA out of memory.",
            }
        ],
        "machine": [
            {"label": "Machine", "value": "lab workstation"},
            {"label": "GPU", "value": "1× RTX 4090 · 24 GB"},
            {"label": "GPU memory", "value": "23.6 GB reserved (98%)"},
        ],
        "suggested_fixes": [
            {
                "id": "smaller_batch",
                "title": "Retry with batch 32",
                "description": "Estimated peak 13.1 GB. Same effective batch with gradient accumulation 2.",
                "action": "rerun",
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
            }
        ],
        "created_at": "2026-12-17T08:00:00Z",
    }
    id: str
    name: str
    preview: bool = Field(description="feature is a preview")
    model_label: str
    model_graph_id: str | None = Field(None)
    coordinator: str = Field(description="where the coordinator runs")
    status: Literal["pending", "running", "paused", "completed", "stopped", "failed"]
    round: int
    settings: FederatedSettings
    epsilon_spent: float | None = Field(None)
    sites: list[FederatedSite]
    created_at: datetime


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
    EXAMPLE: ClassVar[dict[str, Any]] = {"items": [], "next_cursor": None, "total": 23}
    items: list[HubSearchResult]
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
    downloads: int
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


class LabelingItem(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "item_id": "s_04812",
        "file_name": "IMG_04812.jpg",
        "width": 2048,
        "height": 1536,
        "metadata": {"camera": "Canon"},
        "content_url": "/api/v1/datasets/ds_9a10/samples/s_04812/content",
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
                {"label": "Proliferative", "score": 0.03},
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
                "boxes": [{"x": 812, "y": 640, "w": 120, "h": 96, "note": "Hemorrhage region"}],
                "created_at": "2026-12-18T10:02:00Z",
            }
        ],
    }
    item_id: str
    file_name: str
    width: int
    height: int
    metadata: dict[str, str] = Field(description="e.g. camera")
    content_url: str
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


class LogEntry(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "line": 4304,
        "timestamp": "2026-12-18T11:30:47.233Z",
        "level": "info",
        "node_id": "train",
        "message": "epoch 13/20 done train_loss 0.4731 val_loss 0.5049 val_acc 0.901 (12.1 s)",
    }
    line: int = Field(description="stable line number within the run")
    timestamp: datetime
    level: Literal["debug", "info", "warning", "error"]
    node_id: str | None = Field(None)
    message: str


class LogEntryPage(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "items": [
            {
                "line": 4301,
                "timestamp": "2026-12-18T11:30:35.822Z",
                "level": "warning",
                "node_id": "train",
                "message": "dataloader worker 3 slow: batch took 1.9 s (median 0.21 s); disk read wait",
            }
        ],
        "next_cursor": None,
        "prev_cursor": "l4100",
        "total": 4318,
    }
    items: list[LogEntry]
    next_cursor: str | None = Field(None)
    prev_cursor: str | None = Field(None, description="for scrolling up from an 'around' page")
    total: int = Field(description="lines matching node/levels")


class LogSearchResult(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"q": "val_acc", "lines": [4297, 4303, 4304, 4305], "truncated": False}
    q: str
    lines: list[int] = Field(description="matching line numbers in order")
    truncated: bool


class Recipe(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "rc_resnet18_ft",
        "name": "ResNet-18 fine-tune",
        "revision": 9,
        "sha256": "41ab07c3e9f2...",
        "model_graph_id": "mg_retina_resnet18",
        "graph_revision": "7",
        "model_name": None,
        "dataset_id": "ds_8f21",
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
            "mixed_precision": "no",
            "grad_clip": 1.0,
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
    graph_revision: str | None = Field(None)
    model_name: str | None = Field(None, description="Hugging Face model for LM recipes")
    dataset_id: str | None = Field(None)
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
        "peak_memory_gb": 6.8,
        "device_memory_gb": 24.0,
        "memory_breakdown_gb": {"weights": 0.1, "optimizer": 0.1, "activations": 5.9, "workspace": 0.7},
        "effective_batch": 64,
        "total_steps": 4140,
        "minutes_per_run": 25.0,
        "throughput": {"value": 330, "unit": "images/s"},
        "cost": {"amount": 0.42, "currency": "USD", "basis": "on-prem rate"},
        "parameters": {"total": 11200000, "trainable": 11200000},
        "lr_schedule": [[0, 0.0], [500, 0.0003], [4140, 0.0]],
        "fits": [
            {
                "compute_target_id": "gpu-box-1",
                "label": "gpu-box-1 · RTX 4090 24 GB",
                "verdict": "fits",
                "estimated_minutes": 25.0,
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
        "started_at": "2026-12-18T10:06:00Z",
        "ended_at": None,
        "started_by": {"user_id": "u_chethan", "name": "Chethan"},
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
        "execution_id": "9a5e...",
        "run_number": 11,
        "inputs": [
            {
                "kind": "model_graph",
                "label": "retina-resnet18 rev 7",
                "ref": "mg_retina_resnet18@7",
                "sha256": "9f2c41e8a7d0...",
            },
            {"kind": "recipe", "label": "resnet18-finetune", "ref": "rc_resnet18_ft@9", "sha256": "41ab07c3e9f2..."},
            {"kind": "dataset", "label": "fundus-2025-clean@v3", "ref": "ds_8f21@v3", "sha256": "c07e5a12b4d9..."},
            {
                "kind": "container_image",
                "label": "modelwright/trainer",
                "ref": "modelwright/trainer@sha256:7d1e0b9fa3c2...",
                "sha256": "7d1e0b9fa3c2...",
            },
            {"kind": "package_lock", "label": "uv.lock", "ref": "uv.lock", "sha256": "e5a90c2d7718..."},
            {"kind": "code_commit", "label": "ddc8339 · main", "ref": "ddc8339", "sha256": None},
        ],
        "seeds": {"global": 42, "data_loader": 42, "cuda": 42},
        "deterministic": False,
        "cudnn_benchmark": True,
        "hardware": "1× NVIDIA RTX 4090 24 GB · CUDA 12.4 · driver 550.54",
        "software": {"python": "3.12.7", "torch": "2.5.1", "torchvision": "0.20.1"},
        "started_by": {"user_id": "u_chethan", "name": "Chethan"},
        "started_at": "2026-12-14T10:02:00Z",
        "checks": [
            {
                "id": "inputs_pinned",
                "title": "All inputs pinned by hash",
                "detail": "graph, recipe, dataset, image, lock file",
                "status": "good",
            },
            {
                "id": "deterministic",
                "title": "Deterministic mode was off",
                "detail": "a re-run may differ slightly",
                "status": "warning",
            },
        ],
        "reruns": [{"execution_id": "c41b...", "run_number": 14, "started_at": "2026-12-16T09:00:00Z"}],
    }
    execution_id: str
    run_number: int
    inputs: list[RunRecordInputsItem]
    seeds: dict[str, int] = Field(description="global, data_loader, cuda")
    deterministic: bool
    cudnn_benchmark: bool
    hardware: str
    software: dict[str, str] = Field(description="python, torch, torchvision, cuda, driver")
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


class StepLogSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"node_id": "train", "lines": 2100, "warnings": 1, "errors": 0}
    node_id: str | None = Field(None, description="null for run-level lines")
    lines: int
    warnings: int
    errors: int


class StepResourceUsage(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "node_id": "train",
        "samples": [
            {
                "t": "2026-12-13T21:04:10Z",
                "step": 0,
                "gpu_memory_gb": 1.2,
                "gpu_util": 12.0,
                "cpu_percent": 20.0,
                "ram_gb": 14.0,
            },
            {
                "t": "2026-12-13T21:07:12Z",
                "step": 1312,
                "gpu_memory_gb": 24.0,
                "gpu_util": 97.0,
                "cpu_percent": 38.0,
                "ram_gb": 21.0,
            },
        ],
        "limits": {"gpu_memory_gb": 24.0, "ram_gb": 64.0},
        "markers": [{"step": 450, "label": "epoch 1"}, {"step": 1312, "label": "step 412"}],
    }
    node_id: str
    samples: list[StepResourceUsageSamplesItem]
    limits: StepResourceUsageLimits
    markers: list[StepResourceUsageMarkersItem] = Field(description="e.g. epoch boundaries, failure point")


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
    }
    id: str
    provider_id: str = Field(description="e.g. 's3', 'local'")
    uri: str = Field(description="e.g. 's3://retina-raw'")
    access: Literal["read_only", "read_write"]
    status: Literal["connected", "error"]
    detail: str | None = Field(None, description="error text")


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


class Sweep(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "sw_07",
        "name": "lr × batch × LoRA rank",
        "recipe_id": "rc_resnet18_ft",
        "status": "running",
        "strategy": "bayesian",
        "objective": {"metric": "val_accuracy", "direction": "maximize", "label": "val accuracy"},
        "max_trials": 24,
        "parallel_trials": 3,
        "search_space": [
            {
                "key": "learning_rate",
                "label": "Learning rate",
                "kind": "log_uniform",
                "low": 1e-05,
                "high": 0.003,
                "values": None,
            },
            {
                "key": "batch_size",
                "label": "Batch",
                "kind": "choice",
                "low": None,
                "high": None,
                "values": [16, 32, 64],
            },
            {"key": "lora_r", "label": "LoRA rank", "kind": "choice", "low": None, "high": None, "values": [8, 16, 32]},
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
LogEntry.model_rebuild()
LogEntryPage.model_rebuild()
LogSearchResult.model_rebuild()
Recipe.model_rebuild()
RecipeEstimate.model_rebuild()
RecipeEstimateCost.model_rebuild()
RecipeEstimateMemoryBreakdownGb.model_rebuild()
RecipeEstimateParameters.model_rebuild()
RecipeEstimateRequest.model_rebuild()
RecipeEstimateSuggestionsItem.model_rebuild()
RecipeEstimateThroughput.model_rebuild()
RecipeFit.model_rebuild()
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
StepLogSummary.model_rebuild()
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

planned(
    router,
    "GET",
    "/datasets/{dataset_id}",
    screen="Datasets",
    summary="One dataset with its version and item/class counts (extends the existing Dataset model; the list endpoint returns the same extended model)",
    response=DatasetSummary,
)
planned(
    router,
    "GET",
    "/datasets/{dataset_id}/statistics",
    screen="Datasets",
    summary="Class balance, splits, image-size and brightness summaries of one version",
    response=DatasetStatistics,
    query={"version": "str - version id; default the current version"},
)
planned(
    router,
    "GET",
    "/datasets/{dataset_id}/quality",
    screen="Datasets",
    summary="Quality checks of one version (leakage, unknown labels, near-duplicates, unreadable files, label noise, missing labels)",
    response=list[DatasetQualityCheck],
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
)
planned(
    router,
    "GET",
    "/data-sources/connections",
    screen="DataSources",
    summary="Storage connections of the current project (s3://retina-raw read only, ~/data/fundus local)",
    response=list[StorageConnection],
)
planned(
    router,
    "GET",
    "/data-sources/{provider_id}/filters",
    screen="DataSources",
    summary="Suggested filter chips (task, domain, license) for a search, marked suggested from the project's task",
    response=list[HubFilter],
    query={"q": "str - search text", "type": "Literal['datasets','models']"},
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
    summary="All checkpoints of a run's training step with metrics, size, state and the retention summary",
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
    "/pipelines/executions/{execution_id}/log-entries",
    screen="Logs",
    summary="Structured log lines, filterable and paged by line number",
    response=LogEntryPage,
    query={
        "node_id": "str - one step",
        "levels": "str - comma list of debug|info|warning|error; default all",
        "q": "str - substring to highlight (does not filter)",
        "around": "int - line number to centre the page on (jump to a match)",
        "limit": "int - default 200, max 2000",
        "cursor": "str - opaque; pages forward from the last line",
    },
)
planned(
    router,
    "GET",
    "/pipelines/executions/{execution_id}/log-search",
    screen="Logs",
    summary="Line numbers matching a search ('3 of 12', ↑ ↓ navigation)",
    response=LogSearchResult,
    query={"q": "str - required, min 2 chars", "node_id": "str", "levels": "str"},
)
planned(
    router,
    "GET",
    "/pipelines/executions/{execution_id}/log-summary",
    screen="Logs",
    summary="Per-step line, warning and error counts (sidebar badges, footer '4,318 lines · 1 warning · 0 errors')",
    response=list[StepLogSummary],
)
planned(
    router,
    "GET",
    "/pipelines/executions/{execution_id}/logs/download",
    screen="Logs",
    summary="Download logs as text",
    query={"node_id": "str - one step; omit for all", "levels": "str"},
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
)
planned(
    router,
    "GET",
    "/federated-jobs/{job_id}/rounds/{round}/contributions",
    screen="Federated",
    summary="Per-site contribution table for a round",
    response=list[FederatedContribution],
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
