"""Planned contracts: home build screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import Contract, Page, planned
from backend.api.planned.common import JobAccepted, ModelVersionSummary, fundus_tile

router = APIRouter()


class SidebarStatus(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"label": "3 machines · 1 of 6 GPUs busy", "tone": "success"}
    label: str = Field(description="compute and how busy it is, e.g. '3 machines · 1 of 6 GPUs busy'")
    tone: Literal["success", "warning", "error", "neutral"] = Field(description="colour of the status dot")


class SidebarSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "counts": {
            "datasets": 5,
            "data-pipelines": 2,
            "data-sources": 3,
            "labeling": 760,
            "builder": 3,
            "studio": 2,
            "automations": 4,
            "recipes": 2,
            "runs": 12,
            "sweeps": 1,
            "checkpoints": 18,
            "models": 4,
            "evaluation": 3,
            "deployments": 1,
            "batch": 1,
            "artifacts": 31,
        },
        "status": SidebarStatus.EXAMPLE,
        "executor": {"label": "Local · 2 workers idle", "tone": "success"},
    }
    counts: dict[str, int] = Field(description="count shown next to a sidebar item, by item id (navigation/sections.js)")
    status: SidebarStatus
    executor: SidebarStatus = Field(
        description="where pipeline steps run and how busy the workers are, e.g. 'Local · 2 workers idle' "
        "(footer of the projects home sidebar)"
    )


EmptyStateTarget = Literal[
    "pipeline_canvas",
    "templates",
    "dataset_upload",
    "data_sources",
    "model_import",
    "training_recipes",
    "deployments",
    "batch_inference",
]
EmptyStateArea = Literal["runs", "datasets", "models", "deployments"]


class EmptyStateAction(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"label": "Open Pipeline Canvas", "target": "pipeline_canvas", "primary": True}
    label: str = Field(description="button text, e.g. 'Upload…'")
    target: EmptyStateTarget = Field(description="the screen the button opens; the frontend maps it to its route")
    primary: bool = Field(False, description="drawn as the filled button; one per empty state")


class EmptyStateCopy(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "area": "runs",
        "title": "No runs yet",
        "description": "A run appears here each time you start a pipeline. You can watch its progress, logs and "
        "metrics live.",
        "actions": [
            {"label": "Open Pipeline Canvas", "target": "pipeline_canvas", "primary": True},
            {"label": "Start from a Template", "target": "templates", "primary": False},
        ],
        "cli_command": "mw run my-pipeline",
    }
    area: EmptyStateArea = Field(description="the screen (sidebar item id) that shows this when it has nothing")
    title: str
    description: str
    actions: list[EmptyStateAction] = Field(description="buttons in order, the primary one first")
    cli_command: str | None = Field(
        None, description="the same thing from the command line (CLI mw), shown under the buttons; null for none"
    )


class ProjectEmptyStates(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "project_name": "Bird sounds",
        "project_label": "new project",
        "areas": [
            EmptyStateCopy.EXAMPLE,
            {
                "area": "datasets",
                "title": "No datasets yet",
                "description": "Upload files or a folder, or import a public dataset.",
                "actions": [
                    {"label": "Upload…", "target": "dataset_upload", "primary": True},
                    {"label": "Browse Sources", "target": "data_sources", "primary": False},
                ],
                "cli_command": None,
            },
            {
                "area": "models",
                "title": "No models yet",
                "description": "A model is saved here when a training run finishes, or import one.",
                "actions": [
                    {"label": "Import Model", "target": "model_import", "primary": True},
                    {"label": "Learn More", "target": "training_recipes", "primary": False},
                ],
                "cli_command": None,
            },
            {
                "area": "deployments",
                "title": "No deployments yet",
                "description": "Deploy a model as an API on this machine in one step.",
                "actions": [
                    {"label": "Deploy a Model", "target": "deployments", "primary": True},
                    {"label": "Batch Inference", "target": "batch_inference", "primary": False},
                ],
                "cli_command": None,
            },
        ],
    }
    project_name: str = Field(description="the current project (X-Project-Id), shown in the empty screen's subtitle")
    project_label: str | None = Field(
        None, description="short state after the name, e.g. 'new project' while nothing has run; null for none"
    )
    areas: list[EmptyStateCopy] = Field(
        description="what each screen shows when it is empty, in sidebar order; a screen's 'Other empty states' band "
        "lists the other areas the project has nothing in (from their list endpoints)"
    )


class ActivityEvent(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "ev_812",
        "actor": {"user_id": "u_7a1", "name": "Asha K", "initials": "AK"},
        "verb": "model_promoted",
        "text": "Asha promoted retina-classifier v3 to production",
        "target": {"kind": "model_version", "id": "m_retina:3", "label": "retina-classifier v3"},
        "created_at": "2026-12-18T08:10:00Z",
    }
    id: str
    actor: ActorRef | None = Field(None, description="null for system events")
    verb: Literal[
        "run_started",
        "run_finished",
        "run_failed",
        "sweep_finished",
        "dataset_uploaded",
        "model_promoted",
        "comment_added",
        "project_created",
        "member_added",
    ]
    text: str = Field(description="rendered sentence from the backend")
    target: ObjectRef | None = Field(None)
    created_at: datetime


class ActorRef(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"user_id": "u_1", "name": "Chethan", "initials": "CH"}
    user_id: str
    name: str
    initials: str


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


class BestMetric(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "val_accuracy",
        "label": "Best validation accuracy",
        "value": 0.912,
        "run_number": 11,
        "execution_id": "e11...",
        "delta": 0.034,
        "delta_vs_run_number": 7,
    }
    name: str = Field(description="metric key")
    label: str = Field(description="display label from the backend")
    value: float
    run_number: int
    execution_id: str
    delta: float | None = Field(None, description="improvement over the previous best")
    delta_vs_run_number: int | None = Field(None)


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


class DeploymentHealthSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "deployment_id": "d_42",
        "health": "healthy",
        "replicas": 2,
        "requests_24h": 4812,
    }
    deployment_id: str
    health: Literal["healthy", "degraded", "down", "unknown"]
    replicas: int
    requests_24h: int | None = Field(None)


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


class MetricValue(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"name": "macro_f1", "label": "Macro F1", "value": 0.871}
    name: str
    label: str
    value: float


class ModalityTasks(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "modality": "vision",
        "label": "Vision",
        "item_label": "images",
        "dataset_kinds": ["image_folder"],
        "tasks": [{"id": "classification", "label": "Classification", "disabled": False, "disabled_reason": None}],
    }
    modality: str
    label: str
    item_label: str = Field(description="what one example of this modality is called, plural ('images', 'rows')")
    tasks: list[WizardTask]
    dataset_kinds: list[Literal["table", "text", "image_folder", "folder", "file"]] = Field(
        description="dataset kinds that fit"
    )


class ModelCounts(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"registered": 4, "in_production": 1}
    registered: int
    in_production: int


class Notification(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "n_3301",
        "kind": "run_failed",
        "category": "alert",
        "severity": "error",
        "title": "Run #10 failed",
        "text": "Training ran out of GPU memory at batch 64.",
        "actor": None,
        "target": {"kind": "run", "id": "e10...", "label": "#10"},
        "project_id": "p_3f9a1c2b7d10",
        "read": False,
        "created_at": "2026-12-18T08:03:00Z",
    }
    id: str
    kind: Literal["run_finished", "run_failed", "sweep_finished", "export_ready", "drift_warning", "mention"]
    category: Literal["mention", "alert", "info"] = Field(description="drives the filter chips")
    severity: Literal["success", "warning", "error", "info"]
    title: str
    text: str
    actor: ActorRef | None = Field(None, description="for mentions")
    target: ObjectRef = Field(description="what clicking opens")
    project_id: str
    read: bool
    created_at: datetime


class NotificationCounts(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"unread": 4, "mentions_unread": 1, "alerts_unread": 2}
    unread: int
    mentions_unread: int
    alerts_unread: int


class NotificationUpdate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"read": True}
    read: bool


class ObjectRef(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"kind": "run", "id": "6c1e5c1e-...", "label": "#12"}
    kind: Literal[
        "run",
        "model_version",
        "dataset",
        "sweep",
        "pipeline",
        "model_graph",
        "artifact",
        "deployment",
        "evaluation_report",
        "automation",
        "comment",
    ]
    id: str
    label: str


class OnboardingChecklist(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "done": 0,
        "total": 3,
        "steps": [
            {
                "id": "create_project",
                "number": 1,
                "title": "Create a project",
                "description": "A project keeps data, models and runs together.",
                "cta_label": "Create Project",
                "target": "new_project",
                "done": False,
            },
            {
                "id": "add_data",
                "number": 2,
                "title": "Add data",
                "description": "Upload files, connect storage or import from Hugging Face.",
                "cta_label": "Add Data",
                "target": "data_sources",
                "done": False,
            },
            {
                "id": "run_pipeline",
                "number": 3,
                "title": "Run a pipeline",
                "description": "Pick a template or build one on the canvas.",
                "cta_label": "Open Templates",
                "target": "templates",
                "done": False,
            },
        ],
        "tour_url": "https://modelwright.dev/docs/tour",
    }
    steps: list[OnboardingStep]
    done: int
    total: int
    tour_url: str | None = Field(
        None, description="the two-minute product tour ('New here?' card); null hides the button"
    )


class OnboardingStep(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "add_data",
        "number": 2,
        "title": "Add data",
        "description": "Upload files, connect storage or import from Hugging Face.",
        "cta_label": "Add Data",
        "target": "data_sources",
        "done": False,
    }
    id: str
    number: int
    title: str
    description: str
    cta_label: str
    target: Literal["new_project", "data_sources", "templates"] = Field(description="page key the UI maps to a route")
    done: bool


class PipelineCode(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "format": "yaml",
        "text": "name: retina-classifier\nsteps:\n  - id: train\n    type: training\n",
    }
    format: Literal["yaml", "python"]
    text: str


class PipelineDefinition(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "pl_5d2e",
        "project_id": "p_3f9a1c2b7d10",
        "name": "retina-classifier",
        "revision": 14,
        "document": {
            "nodes": [
                {
                    "id": "data",
                    "type": "dataset",
                    "name": "Image folder",
                    "summary": "35,126 images",
                    "settings": {"dataset_id": "ds_fundus2025"},
                    "position": {"x": 16, "y": 40},
                },
                {
                    "id": "preprocess",
                    "type": "preprocessing",
                    "name": "Preprocess",
                    "summary": "224 px · 80/10/10",
                    "settings": {"image_size": 224, "validation_split": 0.1, "test_split": 0.1},
                    "position": {"x": 186, "y": 40},
                },
                {
                    "id": "graph",
                    "type": "model_graph",
                    "name": "Model graph",
                    "summary": "retina-cnn · rev 7",
                    "settings": {"model_graph": "mg_retina_cnn", "graph_revision": "7"},
                    "position": {"x": 16, "y": 190},
                },
                {
                    "id": "train",
                    "type": "training",
                    "name": "Train",
                    "summary": "30 epochs · AdamW",
                    "settings": {
                        "model_type": "graph",
                        "num_epochs": 30,
                        "batch_size": "64",
                        "learning_rate": 0.0003,
                        "optimizer": "adamw",
                        "scheduler": "cosine",
                        "early_stopping_patience": 5,
                    },
                    "position": {"x": 186, "y": 190},
                },
                {
                    "id": "evaluate",
                    "type": "evaluation",
                    "name": "Evaluate",
                    "summary": "accuracy · F1",
                    "settings": {},
                    "position": {"x": 356, "y": 190},
                },
                {
                    "id": "optimize",
                    "type": "optimization",
                    "name": "Optimize",
                    "summary": "int8 · ONNX",
                    "settings": {"optimization_type": "quantization"},
                    "position": {"x": 526, "y": 190},
                },
                {
                    "id": "batch",
                    "type": "batch_inference",
                    "name": "Batch inference",
                    "summary": "on holdout images",
                    "settings": {},
                    "position": {"x": 356, "y": 340},
                    "draft": True,
                },
                {
                    "id": "deploy",
                    "type": "deployment",
                    "name": "Deploy",
                    "summary": "Docker · /predict",
                    "settings": {"deployment_target": "local"},
                    "position": {"x": 526, "y": 340},
                },
            ],
            "edges": [
                {"source": "data", "target": "preprocess"},
                {"source": "graph", "target": "train", "input": "model"},
                {"source": "preprocess", "target": "train", "input": "dataset"},
                {"source": "train", "target": "evaluate"},
                {"source": "evaluate", "target": "optimize"},
                {"source": "optimize", "target": "deploy"},
                {"source": "train", "target": "batch"},
            ],
        },
        "updated_at": "2026-12-18T06:10:00Z",
        "updated_by": None,
        "latest_execution_id": "6c1e...",
        "latest_run": {
            "execution_id": "6c1e...",
            "status": "running",
            "started_at": "2026-12-18T06:05:48Z",
            "step": 4,
            "steps": 8,
            "nodes": {
                "data": {"status": "completed"},
                "preprocess": {"status": "completed"},
                "graph": {"status": "completed", "label": "Pinned"},
                "train": {
                    "status": "running",
                    "progress": 0.64,
                    "epoch": 19,
                    "epochs": 30,
                    "resources": {"cpus": 8, "ram_gb": 12, "gpus": 0},
                },
                "evaluate": {"status": "queued"},
                "optimize": {"status": "waiting"},
                "batch": {"status": "waiting"},
                "deploy": {"status": "waiting"},
            },
            "log_tail": [
                "10:12:04  epoch 18  train_loss 0.412  val_loss 0.468  val_acc 0.861",
                "10:12:41  epoch 19  train_loss 0.398  val_loss 0.462  val_acc 0.866",
                "10:12:41  checkpoint saved · checkpoints/epoch-19",
                "10:12:42  epoch 20  step 212 / 549  lr 2.1e-4",
            ],
        },
    }
    id: str
    project_id: str
    name: str
    revision: int
    document: PipelineDocument
    updated_at: datetime
    updated_by: ActorRef | None = Field(None)
    latest_execution_id: str | None = Field(None)
    latest_run: PipelineRunState | None = Field(
        None, description="the latest run of this pipeline, drawn over the canvas (null before the first run)"
    )


class PipelineDefinitionSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "pl_5d2e",
        "name": "retina-classifier",
        "revision": 14,
        "nodes": 8,
        "updated_at": "2026-12-18T10:10:00Z",
        "updated_by": {"user_id": "u_1", "name": "Chethan", "initials": "CH"},
        "last_run": {
            "execution_id": "6c1e...",
            "run_number": 12,
            "status": "running",
            "current_step": "Train",
            "progress": 0.64,
            "failed_step": None,
        },
    }
    id: str
    name: str
    revision: int
    nodes: int = Field(description="step count")
    updated_at: datetime
    updated_by: ActorRef | None = Field(None)
    last_run: ProjectLastRun | None = Field(None)


class PipelineDefinitionWrite(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "retina-classifier",
        "document": {"nodes": [], "edges": []},
        "base_revision": 14,
    }
    name: str
    document: PipelineDocument
    base_revision: int | None = Field(None, description="required on PUT")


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


class PipelineDocEdge(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"source": "graph", "target": "train", "input": "model"}
    source: str
    target: str
    input: str | None = Field(None, description="target input field when explicit (@stage reference)")


class PipelineDocNode(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "graph",
        "type": "model_graph",
        "name": "Model graph",
        "settings": {"graph_id": "mg_retina_cnn", "revision": 7},
        "position": {"x": 420, "y": 40},
    }
    id: str
    type_: str = Field(
        description="stage id from GET /pipelines/stages ('dataset': an uploaded dataset as the source, planned)",
        alias="type",
    )
    name: str
    summary: str | None = Field(None, description="one line under the name on the canvas, from the settings")
    settings: dict[str, Any] = Field(description="stage config values")
    position: dict[str, float] = Field(description="{x, y}")
    draft: bool = Field(False, description="added from an assistant proposal and not applied yet (drawn dashed)")


class PipelineDocument(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"nodes": [], "edges": []}
    nodes: list[PipelineDocNode]
    edges: list[PipelineDocEdge]


class PipelineNodeRunState(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "status": "running",
        "label": None,
        "progress": 0.64,
        "epoch": 19,
        "epochs": 30,
        "resources": {"cpus": 8, "ram_gb": 12, "gpus": 0},
    }
    status: Literal["waiting", "queued", "running", "paused", "completed", "failed", "stopped", "skipped"] = Field(
        description="'queued': the next step to start, its inputs are on their way (its incoming edge is drawn active)"
    )
    label: str | None = Field(None, description="status text when it differs from the status ('Pinned')")
    progress: float | None = Field(None, description="0..1 while running")
    epoch: int | None = Field(None)
    epochs: int | None = Field(None)
    resources: StepResources | None = Field(None, description="what the scheduler reserved for the step")


class PipelineRunState(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "execution_id": "6c1e...",
        "status": "running",
        "started_at": "2026-12-18T06:05:48Z",
        "step": 4,
        "steps": 8,
        "nodes": {"train": PipelineNodeRunState.EXAMPLE},
        "log_tail": ["10:12:41  epoch 19  train_loss 0.398  val_loss 0.462  val_acc 0.866"],
    }
    execution_id: str
    status: Literal["running", "paused", "completed", "failed", "stopped"]
    started_at: datetime
    step: int = Field(description="1-based number of the step running now (or the last one)")
    steps: int
    nodes: dict[str, PipelineNodeRunState] = Field(description="by document node id")
    log_tail: list[str] = Field(description="last lines of the running step's log, oldest first")


class StepResources(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"cpus": 8, "ram_gb": 12, "gpus": 0}
    cpus: int
    ram_gb: float
    gpus: int


class ProductionModelCard(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "model_version": {
            "model_id": "m_retina",
            "name": "retina-classifier",
            "version": 3,
            "description": "ResNet-18 fine-tune · int8",
            "size_bytes": 11744051,
        },
        "metrics": [{"name": "accuracy", "label": "Accuracy", "value": 0.903}],
        "deployment": {"deployment_id": "d_42", "health": "healthy", "replicas": 2, "requests_24h": 4812},
        "evaluation_report_uri": None,
    }
    model_version: ModelVersionSummary = Field(description="shared, defined by the Models screen")
    metrics: list[MetricValue]
    deployment: DeploymentHealthSummary | None = Field(None)
    evaluation_report_uri: str | None = Field(None, description="opens the Evaluation report")


class ProjectCandidate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"id": "u_7a1", "name": "Asha K", "email": "asha@example.com"}
    id: str
    name: str
    email: str


class ProjectDetail(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "p_3f9a1c2b7d10",
        "name": "Vision experiments",
        "description": "Retina grading",
        "created_at": "2026-12-03T09:14:00Z",
        "role": "admin",
        "member_count": 4,
        "notes": None,
    }
    id: str
    name: str
    description: str | None = Field(None)
    created_at: datetime
    role: Literal["viewer", "developer", "deployer", "admin"]
    member_count: int
    notes: str | None = Field(None, description="markdown")


class ProjectLastRun(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "execution_id": "a1b2...",
        "run_number": 4,
        "status": "failed",
        "current_step": None,
        "progress": None,
        "failed_step": "Train",
    }
    execution_id: str
    run_number: int = Field(description="per-project sequence number shown as #N")
    status: Literal["pending", "running", "paused", "completed", "failed", "cancelled"]
    current_step: str | None = Field(None, description="name of the running step")
    progress: float | None = Field(None, description="0..1 of the running step")
    failed_step: str | None = Field(None, description="name of the step that failed")


class ProjectOverview(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "runs": {"total": 12, "completed": 9, "running": 1, "failed": 2},
        "best_metric": {
            "name": "val_accuracy",
            "label": "Best validation accuracy",
            "value": 0.912,
            "run_number": 11,
            "execution_id": "e11...",
            "delta": 0.034,
            "delta_vs_run_number": 7,
        },
        "metric_series": [
            {"run_number": 1, "execution_id": "e1...", "value": 0.71},
            {"run_number": 2, "execution_id": "e2...", "value": 0.74},
            {"run_number": 3, "execution_id": "e3...", "value": 0.73},
            {"run_number": 4, "execution_id": "e4...", "value": 0.79},
            {"run_number": 5, "execution_id": "e5...", "value": 0.81},
            {"run_number": 6, "execution_id": "e6...", "value": 0.8},
            {"run_number": 7, "execution_id": "e7...", "value": 0.878},
            {"run_number": 8, "execution_id": "e8...", "value": 0.86},
            {"run_number": 9, "execution_id": "e9...", "value": 0.89},
            {"run_number": 11, "execution_id": "e11...", "value": 0.912},
            {"run_number": 12, "execution_id": "e12...", "value": 0.905},
        ],
        "models": {"registered": 4, "in_production": 1},
        "gpu_hours_month": 18.4,
        "gpu_hours_budget": 40.0,
        "storage_bytes": 4509715660,
        "artifact_count": 31,
        "production_model": {
            "model_version": {
                "model_id": "m_retina",
                "name": "retina-classifier",
                "version": 3,
                "description": "ResNet-18 fine-tune · int8",
                "size_bytes": 11744051,
            },
            "metrics": [
                {"name": "accuracy", "label": "Accuracy", "value": 0.903},
                {"name": "macro_f1", "label": "Macro F1", "value": 0.871},
            ],
            "deployment": {"deployment_id": "d_42", "health": "healthy", "replicas": 2, "requests_24h": 4812},
            "evaluation_report_uri": "var/models/retina/eval/report.json",
        },
        "recent_runs": [
            {
                "run_number": 12,
                "execution_id": "e12...",
                "pipeline_name": "retina-finetune",
                "status": "running",
                "metric_value": 0.905,
                "duration_seconds": 2460,
            },
            {
                "run_number": 11,
                "execution_id": "e11...",
                "pipeline_name": "retina-finetune",
                "status": "completed",
                "metric_value": 0.912,
                "duration_seconds": 4320,
            },
            {
                "run_number": 10,
                "execution_id": "e10...",
                "pipeline_name": "retina-sweep-trial",
                "status": "failed",
                "metric_value": None,
                "duration_seconds": 180,
            },
            {
                "run_number": 9,
                "execution_id": "e9...",
                "pipeline_name": "retina-finetune",
                "status": "completed",
                "metric_value": 0.89,
                "duration_seconds": 3480,
            },
            {
                "run_number": 8,
                "execution_id": "e8...",
                "pipeline_name": "data-prep",
                "status": "completed",
                "metric_value": None,
                "duration_seconds": 360,
            },
        ],
        "metric_label": "Validation accuracy",
        "metric_short_label": "Val acc",
    }
    runs: RunCounts
    best_metric: BestMetric | None = Field(None)
    metric_series: list[RunMetricPoint] = Field(description="one point per run that has the metric, oldest first")
    models: ModelCounts | None = Field(None, description="null until the model registry exists")
    gpu_hours_month: float
    gpu_hours_budget: float | None = Field(None)
    storage_bytes: int
    artifact_count: int
    production_model: ProductionModelCard | None = Field(None)
    recent_runs: list[OverviewRun] = Field(
        default_factory=list, description="the project's newest runs (up to 5), newest first"
    )
    metric_label: str | None = Field(None, description="name of the charted metric, e.g. 'Validation accuracy'")
    metric_short_label: str | None = Field(None, description="column heading of the headline metric in recent_runs")


class OverviewRun(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "run_number": 11,
        "execution_id": "e11...",
        "pipeline_name": "retina-finetune",
        "status": "completed",
        "metric_value": 0.912,
        "duration_seconds": 4320,
    }
    run_number: int = Field(description="per-project sequence number shown as #N")
    execution_id: str
    pipeline_name: str
    status: Literal["pending", "running", "paused", "completed", "failed", "cancelled"]
    metric_value: float | None = Field(None, description="the headline metric of the run, null when it has none")
    duration_seconds: float | None = Field(None, description="wall time so far (running) or in all (finished)")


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


class RunCounts(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"total": 12, "completed": 9, "running": 1, "failed": 2}
    total: int
    completed: int
    running: int
    failed: int


class RunMetricPoint(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"run_number": 9, "execution_id": "e9...", "value": 0.89}
    run_number: int
    execution_id: str
    value: float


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


class SearchAction(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "action": "new_sweep",
        "params": {"pipeline_id": "pl_5d2e", "node_id": "train"},
    }
    action: Literal["run_pipeline", "new_sweep", "new_project", "upload_dataset"]
    params: dict[str, str]


class SearchGroup(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "kind": "runs",
        "label": "Runs",
        "items": [
            {
                "id": "6c1e5c1e-...",
                "kind": "run",
                "label": "#12 retina-finetune · training, epoch 14 of 20",
                "hint": "Running",
                "target": {"kind": "run", "id": "6c1e5c1e-...", "label": "#12"},
                "action": None,
            }
        ],
    }
    kind: Literal["actions", "runs", "models", "datasets", "pages", "people"]
    label: str = Field(description="group heading")
    items: list[SearchItem]


class SearchItem(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "act_run_pl_5d2e",
        "kind": "action",
        "label": 'Start training run from "retina-finetune"',
        "hint": None,
        "target": None,
        "action": {"action": "run_pipeline", "params": {"pipeline_id": "pl_5d2e"}},
    }
    id: str
    kind: Literal[
        "action",
        "run",
        "model_version",
        "dataset",
        "model_graph",
        "pipeline",
        "template",
        "evaluation_report",
        "person",
    ]
    label: str
    hint: str | None = Field(None, description="right-hand hint (status, type)")
    target: ObjectRef | None = Field(None, description="what to open; the UI maps kind to a route")
    action: SearchAction | None = Field(None, description="for kind 'action'")


class WizardTask(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "detection",
        "label": "Object detection",
        "disabled": True,
        "disabled_reason": "Coming soon",
    }
    id: str
    label: str
    disabled: bool
    disabled_reason: str | None = Field(None)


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

# The Overview's activity feed as the design shows it (several events, newest first).
_ASHA = {"user_id": "u_7", "name": "Asha K", "initials": "AK"}
_CHETHAN = {"user_id": "u_6", "name": "Chethan", "initials": "CH"}
_RAVI = {"user_id": "u_8", "name": "Ravi S", "initials": "RV"}
ACTIVITY_EXAMPLE: list[dict[str, Any]] = [
    {
        "id": "ev_812",
        "actor": _ASHA,
        "verb": "model_promoted",
        "text": "Asha promoted retina-classifier v3 to production",
        "target": {"kind": "model_version", "id": "m_retina:3", "label": "retina-classifier v3"},
        "created_at": "2026-12-18T10:10:00+05:30",
    },
    {
        "id": "ev_809",
        "actor": _CHETHAN,
        "verb": "run_started",
        "text": "Chethan started run #12 from the canvas",
        "target": {"kind": "run", "id": "e12...", "label": "#12"},
        "created_at": "2026-12-18T09:10:00+05:30",
    },
    {
        "id": "ev_801",
        "actor": _CHETHAN,
        "verb": "sweep_finished",
        "text": 'Sweep "lr × batch" finished 24 trials',
        "target": {"kind": "sweep", "id": "sw_3", "label": "lr × batch"},
        "created_at": "2026-12-17T18:20:00+05:30",
    },
    {
        "id": "ev_795",
        "actor": _RAVI,
        "verb": "dataset_uploaded",
        "text": "Ravi uploaded dataset fundus-2025 (8,412 images)",
        "target": {"kind": "dataset", "id": "ds_fundus", "label": "fundus-2025"},
        "created_at": "2026-12-14T15:40:00+05:30",
    },
    {
        "id": "ev_791",
        "actor": _ASHA,
        "verb": "comment_added",
        "text": "Asha commented on the evaluation report",
        "target": {"kind": "evaluation_report", "id": "ev_rep_3", "label": "retina-classifier v3"},
        "created_at": "2026-12-14T11:05:00+05:30",
    },
]

# The notifications popover as the design shows it: today's unread items in the order shown, then earlier ones.
NOTIFICATIONS_EXAMPLE: list[dict[str, Any]] = [
    {
        "id": "n_3310",
        "kind": "drift_warning",
        "category": "alert",
        "severity": "warning",
        "title": "Drift warning · retina-classifier v3",
        "text": 'Input "brightness" drifted (PSI 0.24). Warning.',
        "actor": None,
        "target": {"kind": "deployment", "id": "d_42", "label": "retina-classifier v3"},
        "project_id": "p_3f9a1c2b7d10",
        "read": False,
        "created_at": "2026-12-18T09:12:00+05:30",
    },
    {
        "id": "n_3309",
        "kind": "mention",
        "category": "mention",
        "severity": "info",
        "title": "Asha mentioned you",
        "text": 'On "Classifier head": "@Chethan adding dropout now."',
        "actor": _ASHA,
        "target": {"kind": "comment", "id": "c_77", "label": "Classifier head"},
        "project_id": "p_3f9a1c2b7d10",
        "read": False,
        "created_at": "2026-12-18T10:51:00+05:30",
    },
    {
        "id": "n_3305",
        "kind": "run_finished",
        "category": "info",
        "severity": "success",
        "title": "Run #12 finished",
        "text": "retina-finetune · val accuracy 0.905 · 1 h 9 m",
        "actor": None,
        "target": {"kind": "run", "id": "e12...", "label": "#12"},
        "project_id": "p_3f9a1c2b7d10",
        "read": False,
        "created_at": "2026-12-18T11:40:00+05:30",
    },
    {
        "id": "n_3301",
        "kind": "run_failed",
        "category": "alert",
        "severity": "error",
        "title": "Run #10 failed",
        "text": "Training ran out of GPU memory at batch 64.",
        "actor": None,
        "target": {"kind": "run", "id": "e10...", "label": "#10"},
        "project_id": "p_3f9a1c2b7d10",
        "read": False,
        "created_at": "2026-12-18T08:03:00+05:30",
    },
    {
        "id": "n_3288",
        "kind": "sweep_finished",
        "category": "info",
        "severity": "success",
        "title": "Sweep finished",
        "text": '"lr × batch × LoRA rank": 24 trials, best 0.912',
        "actor": None,
        "target": {"kind": "sweep", "id": "sw_3", "label": "lr × batch × LoRA rank"},
        "project_id": "p_3f9a1c2b7d10",
        "read": True,
        "created_at": "2026-12-17T16:20:00+05:30",
    },
    {
        "id": "n_3275",
        "kind": "export_ready",
        "category": "info",
        "severity": "info",
        "title": "Export ready",
        "text": "retina-classifier v3 · ONNX · 44.6 MB",
        "actor": None,
        "target": {"kind": "artifact", "id": "art_onnx_3", "label": "retina-classifier v3 · ONNX"},
        "project_id": "p_3f9a1c2b7d10",
        "read": True,
        "created_at": "2026-12-14T12:30:00+05:30",
    },
]

# The command palette's results for "train", as the design shows them.
SEARCH_EXAMPLE: list[dict[str, Any]] = [
    {
        "kind": "actions",
        "label": "Actions",
        "items": [
            {
                "id": "act_run_pl_5d2e",
                "kind": "action",
                "label": 'Start training run from "retina-finetune"',
                "hint": "⌘R",
                "target": None,
                "action": {"action": "run_pipeline", "params": {"pipeline_id": "pl_5d2e"}},
            },
            {
                "id": "act_sweep_pl_5d2e",
                "kind": "action",
                "label": "New hyperparameter sweep on Training…",
                "hint": None,
                "target": None,
                "action": {"action": "new_sweep", "params": {"pipeline_id": "pl_5d2e", "node_id": "train"}},
            },
        ],
    },
    {
        "kind": "runs",
        "label": "Runs",
        "items": [
            {
                "id": "e12...",
                "kind": "run",
                "label": "#12 retina-finetune · training, epoch 14 of 20",
                "hint": "Running",
                "target": {"kind": "run", "id": "e12...", "label": "#12"},
                "action": None,
            },
            {
                "id": "e11...",
                "kind": "run",
                "label": "#11 retina-finetune · trained 1 h 12 m",
                "hint": "Completed",
                "target": {"kind": "run", "id": "e11...", "label": "#11"},
                "action": None,
            },
        ],
    },
    {
        "kind": "models",
        "label": "Models and data",
        "items": [
            {
                "id": "m_retina:3",
                "kind": "model_version",
                "label": "retina-classifier v3 · trained on fundus-2025",
                "hint": "Model",
                "target": {"kind": "model_version", "id": "m_retina:3", "label": "retina-classifier v3"},
                "action": None,
            },
            {
                "id": "ds_fundus:train",
                "kind": "dataset",
                "label": "fundus-2025 · train split",
                "hint": "Dataset",
                "target": {"kind": "dataset", "id": "ds_fundus", "label": "fundus-2025"},
                "action": None,
            },
        ],
    },
    {
        "kind": "pages",
        "label": "Pages",
        "items": [
            {
                "id": "tpl_tabular",
                "kind": "template",
                "label": "Templates › Train a tabular model",
                "hint": None,
                "target": None,
                "action": None,
            },
            {
                "id": "ev_rep_leak",
                "kind": "evaluation_report",
                "label": "Evaluation report · training set leakage check",
                "hint": None,
                "target": {"kind": "evaluation_report", "id": "ev_rep_leak", "label": "training set leakage check"},
                "action": None,
            },
        ],
    },
]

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
    "GET",
    "/projects/candidates",
    screen="NewProject",
    summary="Enabled users the caller can add to a new project (Members field typeahead)",
    response=list[ProjectCandidate],
    query={"q": "str (optional) - name or email prefix", "limit": "int (optional, default 20)"},
)
planned(
    router,
    "GET",
    "/projects/{project_id}",
    screen="Overview",
    summary="One project with member count (header)",
    response=ProjectDetail,
)
planned(
    router,
    "GET",
    "/projects/{project_id}/overview",
    screen="Overview",
    summary="KPI tiles, headline-metric series per run and production model card",
    response=ProjectOverview,
    query={"metric": "str (optional) - metric to chart, default the project's headline metric"},
)
planned(
    router,
    "GET",
    "/activity",
    screen="Overview",
    summary="Project activity feed (X-Project-Id), newest first",
    response=Page[ActivityEvent],
    query={"limit": "int (default 20, max 100)", "cursor": "str (optional)"},
    example={"items": ACTIVITY_EXAMPLE, "next_cursor": "ev_790"},
)
planned(
    router,
    "GET",
    "/search",
    screen="CommandPalette",
    summary="Grouped quick-open results in the current project (X-Project-Id)",
    response=list[SearchGroup],
    example=SEARCH_EXAMPLE,
    query={
        "q": "str - query text without the prefix",
        "scope": "Literal['all','actions','runs','people'] (default 'all'; the UI maps > # @)",
        "limit": "int (default 5 per group, max 20)",
    },
)
planned(
    router,
    "GET",
    "/model-studio/tasks",
    screen="TaskWizard",
    summary="Modalities and the tasks each supports (wizard steps 1-2)",
    response=list[ModalityTasks],
)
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
    "/onboarding",
    screen="Onboarding",
    summary="Getting-started checklist for the caller with done flags",
    response=OnboardingChecklist,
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
planned(
    router,
    "GET",
    "/notifications",
    screen="Notifications",
    summary="Caller's notifications, newest first",
    response=Page[Notification],
    example={"items": NOTIFICATIONS_EXAMPLE, "next_cursor": "n_3270"},
    query={
        "filter": "Literal['all','mentions','alerts'] (default 'all')",
        "unread_only": "bool (default false)",
        "limit": "int (default 20, max 100)",
        "cursor": "str (optional)",
    },
)
planned(
    router,
    "GET",
    "/notifications/counts",
    screen="Notifications",
    summary="Unread counts for the badge and filter chips",
    response=NotificationCounts,
)
planned(
    router,
    "PATCH",
    "/notifications/{notification_id}",
    screen="Notifications",
    summary="Mark one read or unread",
    response=Notification,
    request=NotificationUpdate,
)
planned(
    router,
    "POST",
    "/notifications/read-all",
    screen="Notifications",
    summary="Mark all (optionally one filter) as read",
    response=NotificationCounts,
    query={"filter": "Literal['all','mentions','alerts'] (default 'all')"},
)
planned(
    router,
    "GET",
    "/pipelines/definitions",
    screen="Workspace",
    summary="Saved pipelines of the current project (X-Project-Id)",
    response=list[PipelineDefinitionSummary],
)
planned(
    router,
    "POST",
    "/pipelines/definitions",
    screen="Workspace",
    summary="Create a saved pipeline",
    response=PipelineDefinition,
    request=PipelineDefinitionWrite,
    status_code=201,
)
planned(
    router,
    "GET",
    "/pipelines/definitions/{pipeline_id}",
    screen="Workspace",
    summary="One saved pipeline with its document and latest run id",
    response=PipelineDefinition,
)
planned(
    router,
    "PUT",
    "/pipelines/definitions/{pipeline_id}",
    screen="Workspace",
    summary="Save the canvas (optimistic concurrency on revision)",
    response=PipelineDefinition,
    request=PipelineDefinitionWrite,
)
planned(
    router,
    "DELETE",
    "/pipelines/definitions/{pipeline_id}",
    screen="Workspace",
    summary="Delete a saved pipeline (runs are kept)",
    status_code=204,
)
planned(
    router,
    "GET",
    "/pipelines/definitions/{pipeline_id}/code",
    screen="Workspace",
    summary="Code view of the pipeline",
    response=PipelineCode,
    query={"format": "Literal['yaml','python'] (default 'yaml')"},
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

planned(
    router,
    "GET",
    "/workspace/sidebar",
    screen="Sidebar",
    summary="Counts next to the sidebar items, the compute status line and the executor line of the projects home sidebar",
    response=SidebarSummary,
)
planned(
    router,
    "GET",
    "/workspace/empty-states",
    screen="EmptyStates",
    summary="Title, help text, actions and command-line hint each screen shows when the project has nothing in it",
    response=ProjectEmptyStates,
)
