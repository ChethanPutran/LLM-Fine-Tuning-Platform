"""Planned contracts: home build screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import planned
from backend.api.schemas.base import Contract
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


ActivityEvent.model_rebuild()
ActorRef.model_rebuild()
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
RunCounts.model_rebuild()
RunMetricPoint.model_rebuild()
SearchAction.model_rebuild()
SearchGroup.model_rebuild()
SearchItem.model_rebuild()
WizardTask.model_rebuild()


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

