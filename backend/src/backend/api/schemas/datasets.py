"""Request and response models of the datasets routes (contracts from docs/design/d21)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from pydantic import Field

from backend.api.schemas.base import Contract


class ClassCount(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"name": "Mild", "count": 2443, "share": 0.07}
    name: str
    count: int
    share: float = Field(description="0..1")
    short_label: str | None = Field(None, description="shorter name under a narrow bar ('Prolif.')")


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
