"""The output step: names the dataset a build writes and its format. Planning it checks the settings against its
input; ``core/features/data_pipelines/writer.py`` writes the files during a build."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from backend.core.features.data_pipelines.rows import Row, RunContext, StepError
from backend.core.features.data_pipelines.steps.base import StepDef, StepResult, StepSettings, opt
from backend.core.features.data_pipelines.steps.sources import parquet_available

FORMAT_LABELS = {"image_folder": "Image folder", "csv": "CSV", "jsonl": "JSON Lines", "parquet": "Parquet"}


class OutputSettings(StepSettings):
    dataset: str = Field(
        default="",
        max_length=120,
        description="Building again with the same name adds a version of that dataset",
        json_schema_extra={"label": "Dataset", "type": "text"},
    )
    format: Literal["image_folder", "csv", "jsonl", "parquet"] = Field(
        default="image_folder",
        description="Image folder: one folder per label plus manifest.csv; tables keep images under images/",
        json_schema_extra={
            "label": "Format",
            "type": "select",
            "options": [
                opt("image_folder", FORMAT_LABELS["image_folder"]),
                opt("csv", FORMAT_LABELS["csv"]),
                opt("jsonl", FORMAT_LABELS["jsonl"]),
                opt(
                    "parquet",
                    FORMAT_LABELS["parquet"],
                    None if parquet_available() else "Needs pyarrow (not installed)",
                ),
            ],
        },
    )


def run_output(node_id: str, s: OutputSettings, rows: list[Row], ctx: RunContext) -> StepResult:
    if not s.dataset.strip():
        raise StepError("Name the dataset to write", node_id, "dataset")
    if s.format == "parquet" and not parquet_available():
        raise StepError("Parquet needs pyarrow, which is not installed; choose another format", node_id, "format")
    if s.format == "image_folder" and any(row.image is None for row in rows):
        raise StepError("An image folder needs an image in every row; choose a table format", node_id, "format")
    images = any(row.image is not None for row in rows)
    label = FORMAT_LABELS[s.format] + (" + images" if images and s.format != "image_folder" else "")
    return StepResult(rows, outputs=label)


STEPS = [
    StepDef(
        id="write_dataset",
        name="Write dataset",
        category="output",
        description="Writes the result as a new dataset version.",
        settings=OutputSettings,
        run=run_output,
        summary=lambda s: s.dataset or "not named",
    ),
]
