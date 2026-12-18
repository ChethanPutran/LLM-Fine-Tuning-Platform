"""Ways to start a new project, shown on the projects home (``GET /projects/templates``).

A template only says where the new project opens and, for the pipeline builder, which stage it starts with; it
creates nothing else. The UI renders this list as it comes.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class BuilderPrefill(BaseModel):
    stage: str = Field(..., description="Stage id from GET /pipelines/stages to select in the builder")
    config: dict[str, Any] = Field(default_factory=dict, description="Starting settings of that stage")


class ProjectTemplate(BaseModel):
    id: str
    label: str
    description: str
    icon: str = Field(..., description="Icon key the UI maps to a picture: canvas, image, table or text")
    path: str = Field(..., description="App page the new project opens on")
    prefill: BuilderPrefill | None = None


PROJECT_TEMPLATES: list[ProjectTemplate] = [
    ProjectTemplate(
        id="empty",
        label="Empty canvas",
        description="Add stages to the pipeline canvas and wire them yourself.",
        icon="canvas",
        path="/dashboard?tab=builder",
    ),
    ProjectTemplate(
        id="image",
        label="Image classifier",
        description="Upload an image folder (one sub-folder per class), then train a Model Studio graph on it.",
        icon="image",
        path="/datasets",
    ),
    ProjectTemplate(
        id="tabular",
        label="Tabular model",
        description="Upload a CSV or Parquet table, train a classifier or regressor, then run batch predictions.",
        icon="table",
        path="/datasets",
    ),
    ProjectTemplate(
        id="language",
        label="Language model",
        description="Collect and preprocess text, train a tokenizer and a small model, or fine-tune one with LoRA.",
        icon="text",
        path="/dashboard?tab=builder",
        prefill=BuilderPrefill(stage="data_collection"),
    ),
]
