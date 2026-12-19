"""Request and response models of the recipes routes (contracts from docs/design/d21)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from pydantic import Field

from backend.api.schemas.base import Contract


class ExecutionAccepted(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"execution_id": "0e7c3d0a-4a43-4c39-9a1e-6e6c1b0f2b12"}
    execution_id: str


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
