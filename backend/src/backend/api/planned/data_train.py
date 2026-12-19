"""Planned contracts: data train screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import planned
from backend.api.schemas.base import Contract, Page
from backend.api.schemas.checkpoints import (
    Checkpoint,
    CheckpointList,
    CheckpointListRetention,
    CheckpointPromoteTarget,
    CheckpointRetentionPolicy,
)
from backend.api.schemas.common import JobAccepted, radial_bands, svg_data_url
from backend.api.schemas.datasets import (
    ClassCount,
    DatasetProducer,
    DatasetQualityCheck,
    DatasetSampleRef,
    DatasetSplits,
    DatasetStatistics,
    DatasetSummary,
    DatasetVersion,
    DatasetVersionDiff,
    DatasetVersionDiffSchemaChangesItem,
    Histogram,
    HistogramBinsItem,
    ImageStats,
)
from backend.api.schemas.recipes import (
    ExecutionAccepted,
    Recipe,
    RecipeFormField,
    RecipeFormOption,
    RecipeFormSection,
    RecipeRunRequest,
    RecipeSummary,
    RecipeWrite,
)
from backend.api.schemas.run_failures import (
    FailureAnalysis,
    FailureAnalysisFailedAt,
    FailureAnalysisMachineItem,
    FailureRun,
    FailureRunStep,
    RerunRequest,
    RerunRequestResumeFrom,
    SuggestedFix,
)
from backend.api.schemas.runs import (
    ReproducibilityCheck,
    RunComparison,
    RunComparisonMetricsItem,
    RunDetail,
    RunDetailOrigin,
    RunDetailStartedBy,
    RunRecord,
    RunRecordInputsItem,
    RunRecordRerunsItem,
    RunRecordStartedBy,
    RunStep,
)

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


def _fundus_image() -> str:
    """The example fundus photograph: a 4:3 frame with the retina as a disc, optic disc on the right."""
    cx, cy = 70 + 0.62 * 420, 0.48 * 420
    r = math.hypot(max(cx - 70, 490 - cx), max(cy, 420 - cy))
    bands = [("#F6E0B5", 0, 7), ("#E2A26F", 8, 14), ("#C26B45", 15, 55), ("#8E3F28", 56, 70), ("#1C1C1E", 71, 100)]
    return svg_data_url(
        '<svg xmlns="http://www.w3.org/2000/svg" width="560" height="420" viewBox="0 0 560 420">'
        f'<defs>{radial_bands(cx, cy, r, bands)}</defs><rect width="560" height="420" fill="#1C1C1E"/>'
        '<circle cx="280" cy="210" r="210" fill="url(#g)"/></svg>'
    )


def _fundus_thumb(n: int) -> str:
    """A queue thumbnail of example item n: a small fundus with its own colour and disc position."""
    cx, cy = (0.45 + (n % 4) * 0.05) * 52, (0.45 + (n % 3) * 0.04) * 40
    r = math.hypot(max(cx, 52 - cx), max(cy, 40 - cy))
    tone = ["#C98A6B", "#B5735A", "#D49A7A", "#A86B52", "#C27E60"][n % 5]
    bands = [("#F2D3A8", 0, 10), (tone, 11, 60), ("#1D1D1F", 61, 100)]
    return svg_data_url(
        '<svg xmlns="http://www.w3.org/2000/svg" width="52" height="40" viewBox="0 0 52 40">'
        f'<defs>{radial_bands(cx, cy, r, bands)}</defs><rect width="52" height="40" fill="url(#g)"/></svg>'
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


Annotation.model_rebuild()
AnnotationBoxesItem.model_rebuild()
AnnotationCreate.model_rebuild()
AnnotationCreateBoxesItem.model_rebuild()
Checkpoint.model_rebuild()
CheckpointList.model_rebuild()
CheckpointListRetention.model_rebuild()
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
StorageConnection.model_rebuild()
SuggestedFix.model_rebuild()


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
