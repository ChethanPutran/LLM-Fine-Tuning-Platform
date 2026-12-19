"""Response models of the per-screen empty states of a project."""

from __future__ import annotations

from typing import Any, ClassVar, Literal

from pydantic import Field

from backend.api.schemas.base import Contract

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
