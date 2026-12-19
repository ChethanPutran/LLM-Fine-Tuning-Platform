"""Planned contracts: home build screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import planned
from backend.api.schemas.base import Contract, Page
from backend.api.schemas.common import ActorRef, JobAccepted, fundus_tile
from backend.api.schemas.empty_states import EmptyStateAction, EmptyStateCopy, ProjectEmptyStates
from backend.api.schemas.model_studio import ModalityTasks, WizardTask
from backend.api.schemas.notifications import (
    ActivityEvent,
    Notification,
    NotificationCounts,
    NotificationUpdate,
    ObjectRef,
)
from backend.api.schemas.pipelines import (
    PipelineCode,
    PipelineDefinition,
    PipelineDefinitionSummary,
    PipelineDefinitionWrite,
    PipelineDocEdge,
    PipelineDocNode,
    PipelineDocument,
    PipelineNodeRunState,
    PipelineRunState,
    ProjectLastRun,
    StepResources,
)
from backend.api.schemas.projects import (
    BestMetric,
    DeploymentHealthSummary,
    MetricValue,
    ModelCounts,
    ProductionModelCard,
    ProjectCandidate,
    ProjectDetail,
    ProjectOverview,
    RunCounts,
    RunMetricPoint,
)
from backend.api.schemas.workspace import OnboardingChecklist, OnboardingStep, SearchAction, SearchGroup, SearchItem

router = APIRouter()


class Automation(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "au_1",
        "name": "Retrain when fundus dataset gets ≥500 new images",
        "enabled": True,
        "revision": 3,
        "created_by": {"user_id": "u_1", "name": "Chethan", "initials": "CH"},
        "run_as": "project service account",
        "trigger": {
            "type": "dataset_change",
            "config": {"dataset_id": "ds_fundus_2025", "min_new_rows": 500, "cron": "0 1 * * *"},
            "summary": "fundus-2025 (raw uploads) · ≥500 new rows",
            "config_labels": {"dataset_id": "fundus-2025 (raw uploads)", "cron": "day at 01:00 · cron 0 1 * * *"},
        },
        "conditions": [
            {
                "type": "no_active_run",
                "config": {"pipeline_id": "pl_5d2e"},
                "summary": "No run of retina-finetune is already active",
            },
            {"type": "labelled_share", "config": {"min_share": 0.9}, "summary": "Labelled share of new rows ≥ 90%"},
            {"type": "quality_checks_pass", "config": {}, "summary": "Quality checks pass on new rows"},
        ],
        "actions": [
            {
                "type": "run_pipeline",
                "config": {"pipeline_id": "pl_5d2e", "dataset": "newest"},
                "summary": "Run pipeline retina-finetune",
                "detail": "on the newest dataset version",
            },
            {
                "type": "notify",
                "config": {"channel": "#ml-team"},
                "summary": "Notify #ml-team",
                "detail": "with metrics and a link to the run",
            },
            {
                "type": "promote_if_better",
                "config": {"metric": "accuracy"},
                "summary": "Promote if accuracy ≥ current",
                "detail": "creates retina-classifier v4, keeps v3",
            },
        ],
        "trigger_description": "day at 01:00 · cron 0 1 * * *",
        "next_checks": ["2025-12-19T01:00:00+05:30", "2025-12-20T01:00:00+05:30", "2025-12-21T01:00:00+05:30"],
    }
    id: str
    name: str
    enabled: bool
    revision: int
    created_by: ActorRef | None = Field(None)
    run_as: str = Field(description="e.g. 'project service account'")
    trigger: AutomationStep
    conditions: list[AutomationStep]
    actions: list[AutomationStep]
    trigger_description: str = Field(description="e.g. 'day at 01:00 · cron 0 1 * * *'")
    next_checks: list[datetime]


class AutomationCatalog(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "triggers": [
            {
                "id": "schedule",
                "label": "Schedule",
                "description": "Fires on a cron schedule.",
                "fields": [{"key": "cron", "label": "Check every", "type": "text", "default": "0 1 * * *"}],
                "disabled": False,
            },
            {
                "id": "dataset_change",
                "label": "Dataset change",
                "description": "",
                "fields": [
                    {"key": "dataset_id", "label": "Dataset", "type": "select"},
                    {"key": "min_new_rows", "label": "New rows at least", "type": "number", "default": 500},
                    {"key": "cron", "label": "Check every", "type": "text", "default": "0 1 * * *"},
                ],
                "disabled": False,
            },
            {
                "id": "metric",
                "label": "Metric",
                "description": "Fires when a deployment metric crosses a threshold.",
                "fields": [],
                "disabled": False,
            },
            {
                "id": "webhook",
                "label": "Webhook",
                "description": "Fires on an authenticated POST.",
                "fields": [],
                "disabled": False,
            },
        ],
        "conditions": [
            {
                "id": "no_active_run",
                "label": "No run of a pipeline is already active",
                "description": "",
                "fields": [{"key": "pipeline_id", "label": "Pipeline", "type": "select"}],
                "disabled": False,
            },
            {
                "id": "labelled_share",
                "label": "Labelled share of new rows",
                "description": "",
                "fields": [{"key": "min_share", "label": "At least", "type": "number", "default": 0.9}],
                "disabled": False,
            },
            {
                "id": "quality_checks_pass",
                "label": "Quality checks pass on new rows",
                "description": "",
                "fields": [],
                "disabled": False,
            },
        ],
        "actions": [
            {
                "id": "run_pipeline",
                "label": "Run pipeline",
                "description": "",
                "fields": [{"key": "pipeline_id", "label": "Pipeline", "type": "select"}],
                "disabled": False,
            },
            {
                "id": "notify",
                "label": "Notify",
                "description": "",
                "fields": [{"key": "channel", "label": "Channel", "type": "text"}],
                "disabled": False,
            },
            {
                "id": "promote_if_better",
                "label": "Promote if accuracy ≥ current",
                "description": "Promotion only happens when the new model is at least as accurate as production on the same test split. Otherwise the run is kept for review.",
                "fields": [],
                "disabled": False,
            },
        ],
    }
    triggers: list[AutomationTypeSpec]
    conditions: list[AutomationTypeSpec]
    actions: list[AutomationTypeSpec]


class AutomationRun(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "ar_19",
        "started_at": "2025-12-15T01:00:00+05:30",
        "trigger_summary": "612 new images",
        "execution_id": "e11...",
        "run_number": 11,
        "result": "promoted",
        "result_text": "Promoted v3",
        "duration_seconds": 4440,
    }
    id: str
    started_at: datetime
    trigger_summary: str = Field(description="e.g. '612 new images'")
    execution_id: str | None = Field(None)
    run_number: int | None = Field(None)
    result: Literal["running", "promoted", "kept_for_review", "succeeded", "failed", "skipped"]
    result_text: str = Field(description="e.g. 'Kept for review (−0.4 pts)'")
    duration_seconds: float | None = Field(None)


class AutomationStep(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "type": "quality_checks_pass",
        "config": {},
        "summary": "Quality checks pass on new rows",
    }
    type_: str = Field(description="id from the catalog", alias="type")
    config: dict[str, Any]
    summary: str | None = Field(None, description="read-only, rendered by the backend")
    detail: str | None = Field(None, description="read-only second line under the summary (actions)")
    config_labels: dict[str, str] | None = Field(
        None, description="read-only display text of config values, by key (a dataset's name, a cron in words)"
    )


class AutomationSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "au_1",
        "name": "Retrain when fundus dataset gets ≥500 new images",
        "enabled": True,
        "status": "ok",
        "status_text": "Last run Mon · promoted v3",
    }
    id: str
    name: str
    enabled: bool
    status: Literal["ok", "failed", "fired", "paused", "never_run"]
    status_text: str = Field(description="e.g. 'Last run Mon · promoted v3'")


class AutomationToggle(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"enabled": False}
    enabled: bool


class AutomationTypeSpec(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "webhook",
        "label": "Webhook",
        "description": "Fires on an authenticated POST.",
        "fields": [],
        "disabled": True,
    }
    id: str
    label: str
    description: str
    fields_: list[dict[str, Any]] = Field(
        description="stage-catalog field schema; besides its types, 'probability' is a 0..1 chance drawn as a switch"
        " (off = 0) with its value",
        alias="fields",
    )
    disabled: bool


class AutomationWrite(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "Nightly evaluation on test split 02:00",
        "enabled": True,
        "trigger": {"type": "schedule", "config": {"cron": "0 2 * * *"}},
        "conditions": [],
        "actions": [{"type": "run_pipeline", "config": {"pipeline_id": "pl_eval"}}],
        "base_revision": None,
    }
    name: str
    enabled: bool
    trigger: AutomationStep = Field(description="(summary ignored)")
    conditions: list[AutomationStep]
    actions: list[AutomationStep]
    base_revision: int | None = Field(None, description="required on PUT")


class DataColumnStats(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "label",
        "kind": "categorical",
        "counts": {"Mild": 41},
        "min": None,
        "max": None,
        "mean": None,
        "missing": 0,
    }
    name: str
    kind: Literal["numeric", "categorical", "image", "text"]
    counts: dict[str, int] | None = Field(None)
    min: float | None = Field(None)
    max: float | None = Field(None)
    mean: float | None = Field(None)
    missing: int | None = Field(None)


class DataNodeStats(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "rows_in": 8412,
        "rows_out": 8276,
        "delta": -136,
        "outputs": None,
        "cached_at": "2026-12-18T10:09:00Z",
    }
    rows_in: int | None = Field(None)
    rows_out: int | None = Field(None)
    delta: int | None = Field(None)
    outputs: str | None = Field(None, description="display text for non-row outputs ('3 splits')")
    cached_at: datetime | None = Field(None)


# The DataPipeline design's sample tiles: fundus photos in eight skin tones; augmented copies are turned a little.
_SAMPLE_TONES = ["#C98A6B", "#B5735A", "#D49A7A", "#A86B52", "#C27E60", "#B8805F", "#CF9470", "#AD7056"]


def _sample_thumb(index: int) -> str:
    bands = [("#F2D3A8", 0, 12), (_SAMPLE_TONES[index], 13, 62), ("#1D1D1F", 63, 100)]
    return fundus_tile(92, 70, 0.40 + (index % 3) * 0.10, bands, (index * 3) % 15 if index % 2 else 0)


# The Augment step's cached preview as the DataPipeline design shows it: 8 of 200 sampled rows, originals and
# augmented copies in turn, and the class-balance warning.
_FUNDUS_PREVIEW: dict[str, Any] = {
    "preview_id": "pv_71",
    "node_id": "aug",
    "sampled_rows": 200,
    "samples": [
        {
            "id": "s1",
            "label": "original",
            "before_file": "s1_before.jpg",
            "after_file": "s1_after.jpg",
            "thumbnail_url": _sample_thumb(0),
            "fields": {"label": "No DR"},
        },
        {
            "id": "s2",
            "label": "augmented",
            "before_file": "s2_before.jpg",
            "after_file": "s2_after.jpg",
            "thumbnail_url": _sample_thumb(1),
            "fields": {"label": "No DR"},
        },
        {
            "id": "s3",
            "label": "original",
            "before_file": "s3_before.jpg",
            "after_file": "s3_after.jpg",
            "thumbnail_url": _sample_thumb(2),
            "fields": {"label": "Mild"},
        },
        {
            "id": "s4",
            "label": "augmented",
            "before_file": "s4_before.jpg",
            "after_file": "s4_after.jpg",
            "thumbnail_url": _sample_thumb(3),
            "fields": {"label": "Mild"},
        },
        {
            "id": "s5",
            "label": "original",
            "before_file": "s5_before.jpg",
            "after_file": "s5_after.jpg",
            "thumbnail_url": _sample_thumb(4),
            "fields": {"label": "Moderate"},
        },
        {
            "id": "s6",
            "label": "augmented",
            "before_file": "s6_before.jpg",
            "after_file": "s6_after.jpg",
            "thumbnail_url": _sample_thumb(5),
            "fields": {"label": "Moderate"},
        },
        {
            "id": "s7",
            "label": "original",
            "before_file": "s7_before.jpg",
            "after_file": "s7_after.jpg",
            "thumbnail_url": _sample_thumb(6),
            "fields": {"label": "Severe"},
        },
        {
            "id": "s8",
            "label": "augmented",
            "before_file": "s8_before.jpg",
            "after_file": "s8_after.jpg",
            "thumbnail_url": _sample_thumb(7),
            "fields": {"label": "Severe"},
        },
    ],
    "schema": [{"name": "image", "role": "input", "dtype": "uint8", "shape": [3, 224, 224]}],
    "stats": [{"name": "label", "kind": "categorical", "counts": {"No DR": 120, "Proliferative": 4}}],
    "node_stats": {},
    "diagnostics": [
        {
            "node_id": "aug",
            "severity": "warning",
            "message": 'Class "Proliferative" has 214 rows. Consider oversampling in the Split step.',
            "field": None,
        }
    ],
}


class DataPipeline(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "dp_fundus_prep",
        "name": "fundus-prep",
        "revision": 5,
        "document": {
            "nodes": [
                {
                    "id": "src",
                    "step": "image_folder",
                    "title": "Image folder",
                    "summary": "var/data/fundus-2025",
                    "settings": {"path": "var/data/fundus-2025"},
                    "position": {"x": 20, "y": 60},
                },
                {
                    "id": "clean",
                    "step": "remove_bad_files",
                    "title": "Remove bad files",
                    "summary": "corrupt · duplicates",
                    "settings": {"corrupt": True, "duplicates": True},
                    "position": {"x": 190, "y": 60},
                },
                {
                    "id": "label",
                    "step": "labels_from_csv",
                    "title": "Labels from CSV",
                    "summary": "labels.csv · grade",
                    "settings": {"file": "labels.csv", "column": "grade"},
                    "position": {"x": 190, "y": 220},
                },
                {
                    "id": "resize",
                    "step": "resize_normalise",
                    "title": "Resize + normalise",
                    "summary": "224 × 224 · ImageNet",
                    "settings": {"size": 224, "normalise": "imagenet"},
                    "position": {"x": 360, "y": 140},
                },
                {
                    "id": "split",
                    "step": "split",
                    "title": "Split",
                    "summary": "80 / 10 / 10 · stratified",
                    "settings": {"ratios": [0.8, 0.1, 0.1], "stratified": True},
                    "position": {"x": 530, "y": 140},
                },
                {
                    "id": "aug",
                    "step": "augment",
                    "title": "Augment",
                    "summary": "flip · rotate · jitter",
                    "settings": {
                        "apply_to": "train",
                        "hflip_p": 0.5,
                        "rotation_degrees": 15,
                        "colour_jitter": "brightness 0.2 · contrast 0.2",
                        "copies": 2,
                    },
                    "position": {"x": 530, "y": 300},
                },
                {
                    "id": "out",
                    "step": "write_dataset",
                    "title": "Write dataset",
                    "summary": "fundus-2025-clean",
                    "settings": {"dataset": "fundus-2025-clean", "format": "parquet"},
                    "position": {"x": 700, "y": 220},
                },
            ],
            "edges": [
                {"source": "src", "target": "clean"},
                {"source": "src", "target": "label"},
                {"source": "clean", "target": "resize"},
                {"source": "label", "target": "resize"},
                {"source": "resize", "target": "split"},
                {"source": "split", "target": "aug"},
                {"source": "split", "target": "out"},
                {"source": "aug", "target": "out"},
            ],
        },
        "node_stats": {
            "src": {
                "rows_in": None,
                "rows_out": 8412,
                "delta": None,
                "outputs": None,
                "cached_at": "2026-12-18T06:09:00Z",
            },
            "clean": {
                "rows_in": 8412,
                "rows_out": 8276,
                "delta": -136,
                "outputs": None,
                "cached_at": "2026-12-18T06:09:00Z",
            },
            "label": {
                "rows_in": 8412,
                "rows_out": 8276,
                "delta": None,
                "outputs": None,
                "cached_at": "2026-12-18T06:09:00Z",
            },
            "resize": {
                "rows_in": 8276,
                "rows_out": 8276,
                "delta": None,
                "outputs": None,
                "cached_at": "2026-12-18T06:09:00Z",
            },
            "split": {
                "rows_in": 8276,
                "rows_out": 8276,
                "delta": None,
                "outputs": "3 splits",
                "cached_at": "2026-12-18T06:09:00Z",
            },
            "aug": {
                "rows_in": 6620,
                "rows_out": 19860,
                "delta": 13240,
                "outputs": None,
                "cached_at": "2026-12-18T06:09:00Z",
            },
            "out": {
                "rows_in": 19860,
                "rows_out": None,
                "delta": None,
                "outputs": "Parquet + images",
                "cached_at": None,
            },
        },
        "latest_preview": _FUNDUS_PREVIEW,
        "updated_at": "2026-12-18T05:55:00Z",
    }
    id: str
    name: str
    revision: int
    document: DataPipelineDocument
    node_stats: dict[str, DataNodeStats]
    latest_preview: DataPreview | None = Field(
        None, description="the last preview run on this pipeline (cached), shown under the graph until a new one runs"
    )
    updated_at: datetime


class DataPipelineDocument(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"nodes": [], "edges": []}
    nodes: list[DataPipelineNode]
    edges: list[PipelineDocEdge]


class DataPipelineNode(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "src",
        "step": "image_folder",
        "title": "Image folder",
        "summary": "var/data/fundus-2025",
        "settings": {"path": "var/data/fundus-2025"},
        "position": {"x": 20, "y": 60},
    }
    id: str
    step: str = Field(description="DataStepSpec.id")
    title: str
    summary: str | None = Field(None, description="one line under the title on the graph, from the settings")
    settings: dict[str, Any]
    position: dict[str, float]


class DataPipelineSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "dp_fundus_prep",
        "name": "fundus-prep",
        "output_dataset_name": "fundus-2025-clean",
        "revision": 5,
        "updated_at": "2026-12-18T09:55:00Z",
    }
    id: str
    name: str
    output_dataset_name: str
    revision: int
    updated_at: datetime


class DataPipelineWrite(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "fundus-prep",
        "document": {"nodes": [], "edges": []},
        "base_revision": 5,
    }
    name: str
    document: DataPipelineDocument
    base_revision: int | None = Field(None, description="required on PUT")


class DataPreview(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = _FUNDUS_PREVIEW
    preview_id: str
    node_id: str
    sampled_rows: int
    samples: list[DataSample]
    schema_: list[DatasetField] = Field(alias="schema")
    stats: list[DataColumnStats]
    node_stats: dict[str, DataNodeStats]
    diagnostics: list[PipelineDiagnostic]


class DataPreviewRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"node_id": "aug", "sample_rows": 200}
    node_id: str = Field(description="step to inspect")
    sample_rows: int = Field(description="(default 200, max 1000)")


class DataSample(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "s2",
        "label": "original",
        "before_file": "s2_before.jpg",
        "after_file": "s2_after.jpg",
        "fields": {"label": "Mild"},
    }
    id: str
    label: Literal["original", "augmented"] | None = Field(None)
    before_file: str | None = Field(None, description="file name for the files endpoint")
    after_file: str | None = Field(None)
    thumbnail_url: str | None = Field(
        None, description="inline picture of the sample after the step (data: URL); without it the UI loads after_file"
    )
    fields_: dict[str, Any] = Field(description="non-media values", alias="fields")


class DataStepSpec(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "augment",
        "name": "Augment",
        "category": "transform",
        "description": "Random flips, rotations and colour jitter; adds copies.",
        "fields": [
            {
                "key": "apply_to",
                "label": "Apply to",
                "type": "select",
                "options": [{"value": "train", "label": "Train only"}, {"value": "all", "label": "All splits"}],
                "default": "train",
            },
            {"key": "hflip_p", "label": "Horizontal flip", "type": "probability", "default": 0.5},
            {
                "key": "rotation_degrees",
                "label": "Rotation, degrees",
                "type": "slider",
                "min": 0,
                "max": 45,
                "default": 15,
            },
            {
                "key": "colour_jitter",
                "label": "Colour jitter",
                "type": "text",
                "default": "brightness 0.2 · contrast 0.2",
            },
            {"key": "copies", "label": "Copies per image", "type": "number", "min": 1, "max": 10, "default": 2},
        ],
        "disabled": False,
    }
    id: str
    name: str
    category: Literal["source", "transform", "split", "output"]
    description: str
    fields_: list[dict[str, Any]] = Field(
        description="stage-catalog field schema; besides its types, 'probability' is a 0..1 chance drawn as a switch"
        " (off = 0) with its value",
        alias="fields",
    )
    disabled: bool


class DatasetField(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"name": "label", "role": "label", "dtype": "int64", "shape": []}
    name: str
    role: Literal["input", "label", "other"]
    dtype: str
    shape: list[int | str]


class ImportAnalyseRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "source": "huggingface",
        "model_id": "google/vit-base-patch16-224",
        "file_id": None,
        "trust_remote_code": False,
        "target_graph_id": "mg_retina_resnet18",
    }
    source: str = Field(description="ImportSource.id")
    model_id: str | None = Field(None)
    file_id: str | None = Field(None, description="for python_file (multipart upload)")
    trust_remote_code: bool = Field(description="(default false)")
    target_graph_id: str | None = Field(None, description="graph whose head and dataset decide the head replacement")


class ImportAnalysis(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "analysis_id": "an_5521",
        "model_class": "ViTForImageClassification",
        "note": "config read on the meta device, no weights downloaded yet",
        "graph_nodes": 224,
        "structure_note": "12 encoder blocks",
        "weights_bindable": 198,
        "weights_total": 200,
        "parameters": 86600000,
        "training_bytes_estimate": 3328599654,
        "visual_nodes": 212,
        "opaque_nodes": 12,
        "opaque_note": (
            "Attention internals of the 12 blocks become opaque `external` nodes: you can move, connect and replace "
            "them, but not edit inside. Everything else is editable."
        ),
        "unbound_weights": ["classifier.weight", "classifier.bias"],
        "head_replacement": "The 1000-class head is replaced by a 5-class head for retina grading.",
        "requires_remote_code": False,
    }
    analysis_id: str = Field(description="pass to POST /imports")
    model_class: str
    note: str = Field(description="how it was analysed")
    graph_nodes: int
    structure_note: str = Field(description="e.g. '12 encoder blocks'")
    weights_bindable: int
    weights_total: int
    parameters: int
    training_bytes_estimate: int | None = Field(None)
    visual_nodes: int
    opaque_nodes: int
    opaque_note: str = Field(description="plain text; `backticks` mark code")
    unbound_weights: list[str]
    head_replacement: str | None = Field(None)
    requires_remote_code: bool


class ImportRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "analysis_id": "an_5521",
        "trust_remote_code": False,
        "target_graph_id": None,
        "name": "retina-vit-base",
    }
    analysis_id: str
    trust_remote_code: bool
    target_graph_id: str | None = Field(
        None, description="import as a new revision of this graph; null creates a new graph"
    )
    name: str | None = Field(None)


SANDBOX_NOTE = (
    "Runs in a sandbox: building a model can run library code, so the import happens in an isolated container with "
    "no network after download."
)


class ImportSource(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "huggingface",
        "label": "Hugging Face",
        "input": "model_id",
        "placeholder": "google/vit-base-patch16-224",
        "enabled": True,
        "disabled_reason": None,
        "supports_remote_code": True,
        "sandbox_note": SANDBOX_NOTE,
    }
    id: Literal["torchvision", "timm", "huggingface", "python_file"]
    label: str
    input: Literal["model_id", "file"]
    placeholder: str | None = Field(None)
    enabled: bool
    disabled_reason: str | None = Field(None)
    supports_remote_code: bool
    sandbox_note: str | None = Field(None, description="how the import is isolated, shown under the form")


class InstantiateModelTemplateRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "dataset_id": "ds_fundus_clean",
        "task_id": "classification",
        "num_classes": 5,
        "size": None,
        "name": "retina-resnet18",
    }
    dataset_id: str
    task_id: str
    num_classes: int | None = Field(None, description="default from the dataset")
    size: str | None = Field(None, description="size option id if the template has several")
    name: str | None = Field(None, description="graph name")


class InstantiatedModel(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "package": {"name": "retina-resnet18"},
        "summary": {
            "parameters": 11200000,
            "weights_bytes": 44800000,
            "training_bytes_estimate": 1503238553,
            "batch_example": 32,
        },
        "diagnostics": [],
    }
    package: dict[str, Any] = Field(description="MGIR package for POST /model-graphs")
    summary: dict[str, Any] = Field(
        description="validator summary (parameters, weights_bytes, training_bytes_estimate, batch_example)"
    )
    diagnostics: list[dict[str, Any]] = Field(description="validator diagnostics")


class PipelineDiagnostic(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "node_id": "evaluate",
        "severity": "error",
        "message": "No upstream step produces a model for 'model_path'",
        "field": "model_path",
    }
    node_id: str | None = Field(None)
    severity: Literal["error", "warning"]
    message: str
    field: str | None = Field(None)


class ProjectStats(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "runs": 7,
        "artifacts": 18,
        "modified_at": "2026-12-17T16:40:00Z",
        "last_run": {
            "execution_id": "0b2c...",
            "run_number": 7,
            "status": "completed",
            "current_step": None,
            "progress": None,
            "failed_step": None,
        },
    }
    runs: int = Field(description="number of runs in the project")
    artifacts: int = Field(description="number of recorded run outputs")
    modified_at: datetime = Field(description="last change to anything in the project")
    last_run: ProjectLastRun | None = Field(None)


class ProjectSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "p_3f9a1c2b7d10",
        "name": "Vision experiments",
        "description": "Retina grading",
        "created_at": "2026-12-03T09:14:00Z",
        "role": "admin",
        "is_default": False,
        "stats": {
            "runs": 12,
            "artifacts": 31,
            "modified_at": "2026-12-18T10:12:00Z",
            "last_run": {
                "execution_id": "6c1e5c1e-2b4f-4c55-9a7a-1f0e2d3c4b5a",
                "run_number": 12,
                "status": "running",
                "current_step": "Fine-tune",
                "progress": 0.64,
                "failed_step": None,
            },
        },
    }
    id: str = Field(description="project id ('default' for the shared project)")
    name: str
    description: str | None = Field(None)
    created_at: datetime
    role: Literal["viewer", "developer", "deployer", "admin"] = Field(
        description="caller's role in the project (values as core/identity Role)"
    )
    is_default: bool = Field(description="the shared default project (cannot be renamed or deleted)")
    stats: ProjectStats | None = Field(None, description="only with include=stats")


class SampleProject(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "retina_grading",
        "title": "Retina grading",
        "modality": "vision",
        "modality_label": "Images",
        "description": "Grade diabetic retinopathy from fundus photos with a fine-tuned ResNet.",
        "data_summary": "8,412 images",
        "estimate": "~25 min on GPU",
        "pipeline_template_id": "image_classifier",
        "available": True,
        "unavailable_reason": None,
    }
    id: str
    title: str
    modality: str
    modality_label: str
    description: str
    data_summary: str = Field(description="e.g. '8,412 images'")
    estimate: str = Field(description="e.g. '~25 min on GPU'")
    pipeline_template_id: str
    available: bool
    unavailable_reason: str | None = Field(None)


class SampleProjectCreated(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "project": {
            "id": "p_77ab",
            "name": "Retina grading (sample)",
            "description": "Sample project",
            "created_at": "2026-12-18T10:30:00Z",
            "role": "admin",
            "is_default": False,
            "stats": None,
        },
        "pipeline_id": "pl_9e01",
        "job_id": "job_4f2c",
    }
    project: ProjectSummary
    pipeline_id: str
    job_id: str | None = Field(None, description="data fetch job")


ActivityEvent.model_rebuild()
ActorRef.model_rebuild()
Automation.model_rebuild()
AutomationCatalog.model_rebuild()
AutomationRun.model_rebuild()
AutomationStep.model_rebuild()
AutomationSummary.model_rebuild()
AutomationToggle.model_rebuild()
AutomationTypeSpec.model_rebuild()
AutomationWrite.model_rebuild()
BestMetric.model_rebuild()
DataColumnStats.model_rebuild()
DataNodeStats.model_rebuild()
DataPipeline.model_rebuild()
DataPipelineDocument.model_rebuild()
DataPipelineNode.model_rebuild()
DataPipelineSummary.model_rebuild()
DataPipelineWrite.model_rebuild()
DataPreview.model_rebuild()
DataPreviewRequest.model_rebuild()
DataSample.model_rebuild()
DataStepSpec.model_rebuild()
DatasetField.model_rebuild()
DeploymentHealthSummary.model_rebuild()
EmptyStateAction.model_rebuild()
EmptyStateCopy.model_rebuild()
ImportAnalyseRequest.model_rebuild()
ImportAnalysis.model_rebuild()
ImportRequest.model_rebuild()
ImportSource.model_rebuild()
InstantiateModelTemplateRequest.model_rebuild()
InstantiatedModel.model_rebuild()
MetricValue.model_rebuild()
ModalityTasks.model_rebuild()
ModelCounts.model_rebuild()
Notification.model_rebuild()
NotificationCounts.model_rebuild()
NotificationUpdate.model_rebuild()
ObjectRef.model_rebuild()
OnboardingChecklist.model_rebuild()
OnboardingStep.model_rebuild()
PipelineCode.model_rebuild()
PipelineDefinition.model_rebuild()
PipelineDefinitionSummary.model_rebuild()
PipelineDefinitionWrite.model_rebuild()
PipelineDiagnostic.model_rebuild()
PipelineDocEdge.model_rebuild()
PipelineDocNode.model_rebuild()
PipelineDocument.model_rebuild()
PipelineNodeRunState.model_rebuild()
PipelineRunState.model_rebuild()
StepResources.model_rebuild()
ProductionModelCard.model_rebuild()
ProjectCandidate.model_rebuild()
ProjectDetail.model_rebuild()
ProjectEmptyStates.model_rebuild()
ProjectLastRun.model_rebuild()
ProjectOverview.model_rebuild()
ProjectStats.model_rebuild()
ProjectSummary.model_rebuild()
RunCounts.model_rebuild()
RunMetricPoint.model_rebuild()
SampleProject.model_rebuild()
SampleProjectCreated.model_rebuild()
SearchAction.model_rebuild()
SearchGroup.model_rebuild()
SearchItem.model_rebuild()
WizardTask.model_rebuild()

# The automations list and run history as the design shows them.
AUTOMATIONS_EXAMPLE: list[dict[str, Any]] = [
    AutomationSummary.EXAMPLE,
    {
        "id": "au_2",
        "name": "Nightly evaluation on test split 02:00",
        "enabled": True,
        "status": "ok",
        "status_text": "Last run today 02:00 · passed",
    },
    {
        "id": "au_3",
        "name": "Re-run sweep weekly",
        "enabled": False,
        "status": "paused",
        "status_text": "Paused by Asha",
    },
    {
        "id": "au_4",
        "name": "Roll back if error rate >2% for 10 min",
        "enabled": True,
        "status": "fired",
        "status_text": "Fired 2 Dec · rolled back v2.1",
    },
]
AUTOMATION_RUNS_EXAMPLE: list[dict[str, Any]] = [
    AutomationRun.EXAMPLE,
    {
        "id": "ar_14",
        "started_at": "2025-12-08T01:00:00+05:30",
        "trigger_summary": "540 new images",
        "execution_id": "e7...",
        "run_number": 7,
        "result": "kept_for_review",
        "result_text": "Kept for review (−0.4 pts)",
        "duration_seconds": 3720,
    },
    {
        "id": "ar_9",
        "started_at": "2025-12-02T01:00:00+05:30",
        "trigger_summary": "505 new images",
        "execution_id": "e4...",
        "run_number": 4,
        "result": "failed",
        "result_text": "Failed: worker lost",
        "duration_seconds": 1080,
    },
    {
        "id": "ar_3",
        "started_at": "2025-11-24T01:00:00+05:30",
        "trigger_summary": "731 new images",
        "execution_id": "e2...",
        "run_number": 2,
        "result": "promoted",
        "result_text": "Promoted v2",
        "duration_seconds": 3480,
    },
]

# The sample projects as the Onboarding design shows them.
IMPORT_SOURCES_EXAMPLE: list[dict[str, Any]] = [
    {
        "id": "torchvision",
        "label": "torchvision",
        "input": "model_id",
        "placeholder": "resnet18",
        "enabled": True,
        "disabled_reason": None,
        "supports_remote_code": False,
        "sandbox_note": SANDBOX_NOTE,
    },
    {
        "id": "timm",
        "label": "timm",
        "input": "model_id",
        "placeholder": "vit_tiny_patch16_224",
        "enabled": True,
        "disabled_reason": None,
        "supports_remote_code": False,
        "sandbox_note": SANDBOX_NOTE,
    },
    ImportSource.EXAMPLE,
    {
        "id": "python_file",
        "label": "Python file",
        "input": "file",
        "placeholder": None,
        "enabled": True,
        "disabled_reason": None,
        "supports_remote_code": True,
        "sandbox_note": SANDBOX_NOTE,
    },
]
SAMPLE_PROJECTS_EXAMPLE: list[dict[str, Any]] = [
    SampleProject.EXAMPLE,
    {
        "id": "house_prices",
        "title": "House prices",
        "modality": "tabular",
        "modality_label": "Tabular",
        "description": "Predict sale price from 79 columns with an MLP regressor.",
        "data_summary": "1,460 rows",
        "estimate": "~2 min on CPU",
        "pipeline_template_id": "tabular_classifier",
        "available": True,
        "unavailable_reason": None,
    },
    {
        "id": "tiny_shakespeare",
        "title": "Tiny Shakespeare",
        "modality": "text",
        "modality_label": "Text",
        "description": "Train a small language model and tokenizer from scratch.",
        "data_summary": "1.1 MB text",
        "estimate": "~12 min on GPU",
        "pipeline_template_id": "language_model_from_scratch",
        "available": True,
        "unavailable_reason": None,
    },
]

planned(
    router,
    "POST",
    "/model-studio/templates/{template_id}/instantiate",
    screen="TaskWizard",
    summary="Build a graph package from a template sized for a dataset (head, input shape, size option)",
    response=InstantiatedModel,
    request=InstantiateModelTemplateRequest,
)
planned(
    router,
    "GET",
    "/sample-projects",
    screen="Onboarding",
    summary="Sample projects that ship with data and a ready pipeline",
    response=list[SampleProject],
    example=SAMPLE_PROJECTS_EXAMPLE,
)
planned(
    router,
    "POST",
    "/sample-projects/{sample_id}/instantiate",
    screen="Onboarding",
    summary="Create a project from a sample: project, dataset and saved pipeline",
    response=SampleProjectCreated,
    status_code=202,
)
# The data steps of the fundus-prep graph, as the DataPipeline design shows them: one source, the transforms, a split
# and an output (the legend's order).
DATA_STEPS_EXAMPLE: list[dict[str, Any]] = [
    {
        "id": "image_folder",
        "name": "Image folder",
        "category": "source",
        "description": "Images in class sub-folders, or a flat folder with a labels file.",
        "fields": [{"key": "path", "label": "Folder", "type": "text"}],
        "disabled": False,
    },
    {
        "id": "remove_bad_files",
        "name": "Remove bad files",
        "category": "transform",
        "description": "Drops files that do not decode and exact duplicates.",
        "fields": [
            {"key": "corrupt", "label": "Corrupt files", "type": "boolean", "default": True},
            {"key": "duplicates", "label": "Duplicates", "type": "boolean", "default": True},
        ],
        "disabled": False,
    },
    {
        "id": "labels_from_csv",
        "name": "Labels from CSV",
        "category": "transform",
        "description": "Joins a label column from a CSV file by file name.",
        "fields": [
            {"key": "file", "label": "CSV file", "type": "text"},
            {"key": "column", "label": "Label column", "type": "text"},
        ],
        "disabled": False,
    },
    {
        "id": "resize_normalise",
        "name": "Resize + normalise",
        "category": "transform",
        "description": "Resizes images to a square and normalises the channels.",
        "fields": [
            {"key": "size", "label": "Size, px", "type": "number", "min": 16, "max": 1024, "default": 224},
            {
                "key": "normalise",
                "label": "Normalise",
                "type": "select",
                "options": [{"value": "imagenet", "label": "ImageNet"}, {"value": "none", "label": "None"}],
                "default": "imagenet",
            },
        ],
        "disabled": False,
    },
    {
        "id": "split",
        "name": "Split",
        "category": "split",
        "description": "Train, validation and test splits, stratified by label.",
        "fields": [{"key": "stratified", "label": "Stratified", "type": "boolean", "default": True}],
        "disabled": False,
    },
    DataStepSpec.EXAMPLE,
    {
        "id": "write_dataset",
        "name": "Write dataset",
        "category": "output",
        "description": "Writes the result as a new dataset version.",
        "fields": [{"key": "dataset", "label": "Dataset", "type": "text"}],
        "disabled": False,
    },
]
planned(
    router,
    "GET",
    "/data-pipelines/steps",
    screen="DataPipeline",
    summary="Catalog of data steps (source, transform, split, output) with their form fields",
    response=list[DataStepSpec],
    example=DATA_STEPS_EXAMPLE,
)
planned(
    router,
    "GET",
    "/data-pipelines",
    screen="DataPipeline",
    summary="Data pipelines of the current project",
    response=list[DataPipelineSummary],
)
planned(
    router,
    "POST",
    "/data-pipelines",
    screen="DataPipeline",
    summary="Create a data pipeline",
    response=DataPipeline,
    request=DataPipelineWrite,
    status_code=201,
)
planned(
    router,
    "GET",
    "/data-pipelines/{data_pipeline_id}",
    screen="DataPipeline",
    summary="Document plus per-step stats of the last preview or build",
    response=DataPipeline,
)
planned(
    router,
    "PUT",
    "/data-pipelines/{data_pipeline_id}",
    screen="DataPipeline",
    summary="Save the graph (optimistic concurrency)",
    response=DataPipeline,
    request=DataPipelineWrite,
)
planned(
    router,
    "DELETE",
    "/data-pipelines/{data_pipeline_id}",
    screen="DataPipeline",
    summary="Delete (built datasets are kept)",
    status_code=204,
)
planned(
    router,
    "GET",
    "/data-pipelines/{data_pipeline_id}/yaml",
    screen="DataPipeline",
    summary="YAML tab: the document as YAML",
    response=PipelineCode,
)
planned(
    router,
    "POST",
    "/data-pipelines/{data_pipeline_id}/previews",
    screen="DataPipeline",
    summary="Run the graph on a sample and return before/after rows at one step, schema, stats and diagnostics",
    response=DataPreview,
    request=DataPreviewRequest,
)
planned(
    router,
    "GET",
    "/data-pipelines/{data_pipeline_id}/previews/{preview_id}/files/{file_name}",
    screen="DataPipeline",
    summary="A sample image/file of a preview",
)
planned(
    router,
    "POST",
    "/data-pipelines/{data_pipeline_id}/builds",
    screen="DataPipeline",
    summary="Build Dataset: run the full graph and write a new dataset version",
    response=JobAccepted,
    status_code=202,
)
planned(
    router,
    "GET",
    "/model-studio/import-sources",
    screen="ImportModel",
    summary="Import sources (tabs) and their inputs",
    response=list[ImportSource],
    example=IMPORT_SOURCES_EXAMPLE,
)
planned(
    router,
    "POST",
    "/model-studio/imports/analyses",
    screen="ImportModel",
    summary="Analyse a model: build it on the meta device (config only, no weights) and map it to MGIR",
    response=ImportAnalysis,
    request=ImportAnalyseRequest,
)
planned(
    router,
    "POST",
    "/model-studio/imports",
    screen="ImportModel",
    summary="Import: download weights in the sandbox, build the graph, bind weights, replace the head",
    response=JobAccepted,
    request=ImportRequest,
    status_code=202,
)
planned(
    router,
    "GET",
    "/automations/catalog",
    screen="Automations",
    summary="Trigger, condition and action types with their form fields",
    response=AutomationCatalog,
)
planned(
    router,
    "GET",
    "/automations",
    screen="Automations",
    summary="Automations of the current project (sidebar list)",
    response=list[AutomationSummary],
    example=AUTOMATIONS_EXAMPLE,
)
planned(
    router,
    "POST",
    "/automations",
    screen="Automations",
    summary="Create (+ New and Duplicate)",
    response=Automation,
    request=AutomationWrite,
    status_code=201,
)
planned(
    router,
    "GET",
    "/automations/{automation_id}",
    screen="Automations",
    summary="One automation with next scheduled checks",
    response=Automation,
)
planned(
    router,
    "PUT",
    "/automations/{automation_id}",
    screen="Automations",
    summary="Save",
    response=Automation,
    request=AutomationWrite,
)
planned(
    router,
    "PATCH",
    "/automations/{automation_id}",
    screen="Automations",
    summary="Enable or pause (toggle)",
    response=AutomationSummary,
    request=AutomationToggle,
)
planned(
    router,
    "DELETE",
    "/automations/{automation_id}",
    screen="Automations",
    summary="Delete",
    status_code=204,
)
planned(
    router,
    "POST",
    "/automations/{automation_id}/runs",
    screen="Automations",
    summary="Run Now: evaluate conditions and run actions immediately",
    response=AutomationRun,
    status_code=202,
)
planned(
    router,
    "GET",
    "/automations/{automation_id}/runs",
    screen="Automations",
    summary="Run history",
    response=Page[AutomationRun],
    example={"items": AUTOMATION_RUNS_EXAMPLE, "next_cursor": None},
    query={"limit": "int (default 20)", "cursor": "str (optional)"},
)

