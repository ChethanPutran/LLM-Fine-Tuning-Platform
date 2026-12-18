"""Pipeline templates: ready-made stage sequences for the Templates gallery (d21 "Templates", ISS-0059).

A template is an ordered list of stages from the stage catalog with starting settings. A run chains the stages in
order, and empty inputs are wired from the nearest upstream step that produces them (artifact_resolver), so a
template needs no explicit artifact references. Inputs the user must give (a topic, an uploaded dataset, a Model
Studio graph) are listed in ``inputs``. ``check_templates`` validates every template against the catalog; a test runs
it, so a renamed stage or field fails CI instead of breaking the gallery.

Instantiating a template returns builder stages ({id, type, name, config}) that the pipeline canvas loads. Saving the
result as a pipeline definition waits for the definitions store (d21 "Workspace").
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from backend.core.pipeline_engine.stage_catalog import stage_catalog

MODALITY_LABELS: dict[str, str] = {
    "text": "Text",
    "image": "Images",
    "tabular": "Tables",
}


class TemplateStepDef(BaseModel):
    key: str = Field(description="Step id within the template")
    stage: str = Field(description="Stage id from GET /pipelines/stages")
    config: dict[str, Any] = Field(default_factory=dict, description="Starting settings; the catalog fills the rest")


class TemplateInputDef(BaseModel):
    step: str = Field(description="Key of the step the input belongs to")
    field: str = Field(description="Field key in that stage's settings")
    help: str = Field(description="What to give, in a sentence")


class TemplateDef(BaseModel):
    id: str
    name: str
    description: str
    modality: str
    tags: list[str] = Field(default_factory=list)
    steps: list[TemplateStepDef]
    inputs: list[TemplateInputDef] = Field(default_factory=list)
    disabled_reason: str | None = None


TEMPLATES: list[TemplateDef] = [
    TemplateDef(
        id="language_model_from_scratch",
        name="Language model from scratch",
        description="Collect text on a topic, clean it, train a tokenizer and a small GPT, then evaluate it.",
        modality="text",
        tags=["gpt", "tokenizer", "scratch"],
        steps=[
            TemplateStepDef(key="collect", stage="data_collection"),
            TemplateStepDef(key="clean", stage="preprocessing"),
            TemplateStepDef(key="tokenizer", stage="tokenization"),
            TemplateStepDef(key="train", stage="training", config={"model_type": "gpt", "init": "scratch"}),
            TemplateStepDef(key="evaluate", stage="evaluation"),
        ],
        inputs=[TemplateInputDef(step="collect", field="topic", help="The subject to collect documents about.")],
    ),
    TemplateDef(
        id="fine_tune_and_serve",
        name="Fine-tune and serve a pretrained model",
        description=(
            "Fine-tune a pretrained GPT-2 on collected text, evaluate it, quantize it to int8 and serve it "
            "on this machine."
        ),
        modality="text",
        tags=["gpt", "pretrained", "quantization", "deployment"],
        steps=[
            TemplateStepDef(key="collect", stage="data_collection"),
            TemplateStepDef(key="clean", stage="preprocessing"),
            TemplateStepDef(
                key="train",
                stage="training",
                config={"model_type": "gpt", "init": "pretrained", "model_name": "distilgpt2"},
            ),
            TemplateStepDef(key="evaluate", stage="evaluation"),
            TemplateStepDef(key="quantize", stage="optimization", config={"optimization_type": "quantization"}),
            TemplateStepDef(key="serve", stage="deployment", config={"deployment_target": "local"}),
        ],
        inputs=[TemplateInputDef(step="collect", field="topic", help="The subject to collect documents about.")],
    ),
    TemplateDef(
        id="tabular_classifier",
        name="Tabular classifier",
        description=(
            "Train a Model Studio graph on an uploaded CSV or Parquet table, evaluate it and predict a "
            "whole dataset in batch."
        ),
        modality="tabular",
        tags=["model studio", "classification", "batch"],
        steps=[
            TemplateStepDef(key="graph", stage="model_graph"),
            TemplateStepDef(key="train", stage="training", config={"model_type": "graph", "graph_task": "auto"}),
            TemplateStepDef(key="evaluate", stage="evaluation"),
            TemplateStepDef(key="predict", stage="batch_inference"),
        ],
        inputs=[
            TemplateInputDef(step="graph", field="model_graph", help="A graph saved in Model Studio."),
            TemplateInputDef(
                step="train", field="dataset_path", help="An uploaded table (Datasets); the last column is the target."
            ),
        ],
    ),
    TemplateDef(
        id="image_classifier",
        name="Image classifier",
        description="Train a Model Studio graph on an uploaded image folder (one sub-folder per class) and evaluate it.",
        modality="image",
        tags=["model studio", "classification", "images"],
        steps=[
            TemplateStepDef(key="graph", stage="model_graph"),
            TemplateStepDef(
                key="train", stage="training", config={"model_type": "graph", "graph_task": "classification"}
            ),
            TemplateStepDef(key="evaluate", stage="evaluation"),
        ],
        inputs=[
            TemplateInputDef(step="graph", field="model_graph", help="A graph saved in Model Studio."),
            TemplateInputDef(
                step="train", field="dataset_path", help="An uploaded image folder with one sub-folder per class."
            ),
        ],
    ),
]


# --- responses -----------------------------------------------------------------------------------------------------


class TemplateStep(BaseModel):
    key: str
    stage: str = Field(description="Stage id from GET /pipelines/stages")
    name: str = Field(description="Stage name, as the catalog gives it")
    color: str | None = None
    config: dict[str, Any] = Field(default_factory=dict, description="Settings the template sets")


class TemplateInput(BaseModel):
    step: str
    stage: str
    field: str
    label: str = Field(description="Field label from the stage catalog")
    help: str


class PipelineTemplate(BaseModel):
    id: str
    name: str
    description: str
    modality: str
    modality_label: str
    tags: list[str]
    steps: list[TemplateStep]
    inputs: list[TemplateInput]
    disabled: bool = False
    disabled_reason: str | None = None


class Modality(BaseModel):
    id: str
    label: str


class TemplateGallery(BaseModel):
    templates: list[PipelineTemplate]
    modalities: list[Modality] = Field(description="Filters for the gallery, in display order")


class BuilderStage(BaseModel):
    id: str = Field(description="New stage id for the pipeline canvas")
    type: str = Field(description="Stage id from GET /pipelines/stages")
    name: str
    config: dict[str, Any]


class InstantiatedTemplate(BaseModel):
    template_id: str
    stages: list[BuilderStage] = Field(description="Stages in run order, with the catalog defaults filled in")


class TemplateNotFound(LookupError):
    """No template with this id."""


# --- catalog helpers -----------------------------------------------------------------------------------------------


def _catalog() -> dict[str, dict[str, Any]]:
    return {stage["id"]: stage for stage in stage_catalog()}


def _fields(stage: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {f["key"]: f for f in [*stage.get("fields", []), *stage.get("advancedFields", [])]}


def check_templates(templates: list[TemplateDef] | None = None) -> list[str]:
    """Problems of the templates against the stage catalog; empty when every template is usable."""
    catalog = _catalog()
    problems: list[str] = []
    for template in templates if templates is not None else TEMPLATES:
        where = f"template {template.id}"
        if template.modality not in MODALITY_LABELS:
            problems.append(f"{where}: unknown modality {template.modality!r}")
        keys = [step.key for step in template.steps]
        if len(set(keys)) != len(keys):
            problems.append(f"{where}: step keys repeat")
        produced: set[str] = set()
        given = {(i.step, i.field) for i in template.inputs}
        for step in template.steps:
            stage = catalog.get(step.stage)
            if stage is None:
                problems.append(f"{where}: unknown stage {step.stage!r}")
                continue
            fields = _fields(stage)
            for key, value in step.config.items():
                field = fields.get(key)
                if field is None:
                    problems.append(f"{where}: stage {step.stage} has no field {key!r}")
                elif field.get("options") and value not in {o["value"] for o in field["options"]}:
                    problems.append(f"{where}: {step.stage}.{key} = {value!r} is not one of its options")
            for key, field in fields.items():
                needs_value = field.get("required") and field.get("default") is None and field.get("type") != "artifact"
                if needs_value and key not in step.config and (step.key, key) not in given:
                    problems.append(f"{where}: {step.stage}.{key} is required; set it or list it in inputs")
            # A required kind comes from an earlier step, or from an input field of this step that accepts it.
            supplied = {kind for (s, k) in given if s == step.key for kind in fields.get(k, {}).get("accept", [])}
            for kind in stage.get("requires", []):
                if kind not in produced and kind not in supplied:
                    problems.append(f"{where}: {step.stage} needs {kind} from an earlier step or an input")
            produced.update(p["kind"] for p in stage.get("produces", []))
        for item in template.inputs:
            owner = next((s for s in template.steps if s.key == item.step), None)
            if owner is None:
                problems.append(f"{where}: input names unknown step {item.step!r}")
            elif owner.stage in catalog and item.field not in _fields(catalog[owner.stage]):
                problems.append(f"{where}: input {item.step}.{item.field} is not a field of {owner.stage}")
    return problems


def _describe(template: TemplateDef, catalog: dict[str, dict[str, Any]]) -> PipelineTemplate:
    steps = {s.key: s for s in template.steps}
    return PipelineTemplate(
        id=template.id,
        name=template.name,
        description=template.description,
        modality=template.modality,
        modality_label=MODALITY_LABELS.get(template.modality, template.modality),
        tags=template.tags,
        steps=[
            TemplateStep(
                key=s.key,
                stage=s.stage,
                name=catalog[s.stage]["name"],
                color=catalog[s.stage].get("color"),
                config=s.config,
            )
            for s in template.steps
        ],
        inputs=[
            TemplateInput(
                step=i.step,
                stage=steps[i.step].stage,
                field=i.field,
                label=_fields(catalog[steps[i.step].stage])[i.field].get("label", i.field),
                help=i.help,
            )
            for i in template.inputs
        ],
        disabled=template.disabled_reason is not None,
        disabled_reason=template.disabled_reason,
    )


def _find(template_id: str) -> TemplateDef:
    for template in TEMPLATES:
        if template.id == template_id:
            return template
    raise TemplateNotFound(f"No pipeline template '{template_id}'")


def gallery() -> TemplateGallery:
    catalog = _catalog()
    used = {t.modality for t in TEMPLATES}
    return TemplateGallery(
        templates=[_describe(t, catalog) for t in TEMPLATES],
        modalities=[Modality(id=m, label=label) for m, label in MODALITY_LABELS.items() if m in used],
    )


def get_template(template_id: str) -> PipelineTemplate:
    return _describe(_find(template_id), _catalog())


def instantiate(template_id: str) -> InstantiatedTemplate:
    """Builder stages for the template: catalog defaults, then the template's settings."""
    template = _find(template_id)
    if template.disabled_reason:
        raise ValueError(f"Template '{template_id}' is not available yet: {template.disabled_reason}")
    catalog = _catalog()
    stages: list[BuilderStage] = []
    for step in template.steps:
        stage = catalog[step.stage]
        defaults = {key: f["default"] for key, f in _fields(stage).items() if f.get("default") is not None}
        stages.append(
            BuilderStage(
                id=f"{step.stage}-{uuid4().hex[:8]}",
                type=step.stage,
                name=stage["name"],
                config={**defaults, **step.config},
            )
        )
    return InstantiatedTemplate(template_id=template.id, stages=stages)
