"""Request and response models of model cards."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar

from pydantic import Field

from backend.api.schemas.base import Contract
from backend.api.schemas.evaluation import EvaluationSlice


class ModelCard(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "model_name": "retina-classifier",
        "version": 3,
        "stage": "production",
        "owner": "Asha Kumar",
        "updated_by": "Asha Kumar",
        "updated_at": "2026-12-15T11:00:00Z",
        "sections": {
            "summary": "Grades diabetic retinopathy from fundus photographs into 5 levels",
            "intended_use": (
                "Screening support: flags fundus images that need review by an ophthalmologist."
                " Outputs a grade and per-class probabilities."
            ),
            "out_of_scope": [
                "Final diagnosis without a clinician in the loop",
                "Images from cameras not in the training data, or non-fundus images",
                "Patients under 18 (not represented in the data)",
            ],
            "limitations": (
                "Accuracy on Canon images is 3 points lower and drops further on low-quality images."
                " Proliferative cases are rare (44 in test), so their recall (0.75) has a wide uncertainty."
            ),
            "ethical_considerations": (
                "Images were de-identified before upload. Errors that under-grade disease are the costliest;"
                " the threshold is tuned for recall on Moderate and above."
            ),
            "licence": "Internal use only",
        },
        "training_data": {
            "dataset_uri": "/app/var/data/processed/11",
            "dataset_name": "fundus-2025-clean@v3",
            "samples": 8276,
            "sample_unit": "images",
            "sample_note": "after cleaning",
            "split": "80 / 10 / 10 stratified by grade",
            "notes": "Two camera models: Topcon (62%) and Canon (38%).",
        },
        "metric_labels": {"accuracy": "Accuracy", "macro_f1": "Macro F1"},
        "slices": [
            {
                "name": "All test images",
                "samples": 828,
                "metrics": {"accuracy": 0.903, "macro_f1": 0.844},
                "delta_vs_overall": {"accuracy": 0.0, "macro_f1": 0.0},
                "status": "meets_target",
            },
            {
                "name": "Camera: Topcon",
                "samples": 512,
                "metrics": {"accuracy": 0.921, "macro_f1": 0.866},
                "delta_vs_overall": {"accuracy": 0.018, "macro_f1": 0.022},
                "status": "meets_target",
            },
            {
                "name": "Camera: Canon",
                "samples": 316,
                "metrics": {"accuracy": 0.873, "macro_f1": 0.809},
                "delta_vs_overall": {"accuracy": -0.03, "macro_f1": -0.035},
                "status": "below_target",
            },
            {
                "name": "Image quality: low",
                "samples": 97,
                "metrics": {"accuracy": 0.804, "macro_f1": 0.731},
                "delta_vs_overall": {"accuracy": -0.099, "macro_f1": -0.113},
                "status": "below_target",
            },
        ],
        "facts": [
            {"key": "version", "label": "Version", "value": "v3 · 15 Dec 2026"},
            {"key": "owner", "label": "Owner", "value": "Asha Kumar"},
            {"key": "licence", "label": "Licence", "value": "Internal use only"},
            {"key": "architecture", "label": "Architecture", "value": "ResNet-18, fine-tuned"},
            {"key": "size", "label": "Size", "value": "11.2 MB int8 · 11.7 M params"},
            {"key": "trained_on", "label": "Trained on", "value": "run #11 · 1× RTX 4090"},
            {"key": "input", "label": "Input", "value": "RGB image, 224 × 224"},
            {"key": "output", "label": "Output", "value": "5 grades + probabilities"},
            {"key": "serving", "label": "Serving", "value": "dep-7f3a · Docker"},
        ],
        "usage": {
            "python": (
                "from modelwright import Model\n"
                'm = Model.load("retina-classifier:v3")\n'
                'm.predict("eye.jpg")  # {"grade": "Moderate", "p": 0.71}'
            )
        },
        "evaluation_report_id": "e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a",
        "model_uri": "/app/var/models/optimization/11",
    }
    model_name: str
    version: int
    stage: str | None = Field(None, description="ModelVersionSummary.stage; None when the version has none")
    owner: str | None = Field(None, description="user display name")
    updated_by: str | None = Field(None)
    updated_at: datetime | None = Field(None)
    sections: ModelCardSections
    training_data: ModelCardTrainingData | None = Field(None)
    metric_labels: dict[str, str] = Field(
        default_factory=dict, description="display names of the slice metrics, e.g. {'macro_f1': 'Macro F1'}"
    )
    slices: list[EvaluationSlice]
    facts: list[ModelCardFact] = Field(description="key facts in display order")
    usage: dict[str, str] = Field(description="snippets keyed by language")
    evaluation_report_id: str | None = Field(None)
    model_uri: str


class ModelCardFact(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"key": "size", "label": "Size", "value": "11.2 MB int8 · 11.7 M params"}
    key: str = Field(
        description="stable key: version, owner, licence, architecture, size, trained_on, input, output, serving"
    )
    label: str
    value: str = Field(description="formatted by the backend")


class ModelCardSections(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "summary": "Grades diabetic retinopathy from fundus photographs into 5 levels",
        "intended_use": "Screening support: flags fundus images that need review by an ophthalmologist.",
        "out_of_scope": [
            "Final diagnosis without a clinician in the loop",
            "Patients under 18 (not represented in the data)",
        ],
        "limitations": "Accuracy on Canon images is 3 points lower...",
        "ethical_considerations": "Images were de-identified before upload.",
        "licence": "Internal use only",
    }
    summary: str = Field(description="one-line description")
    intended_use: str = Field(description="(markdown)")
    out_of_scope: list[str]
    limitations: str = Field(description="(markdown)")
    ethical_considerations: str = Field(description="(markdown)")
    licence: str


class ModelCardTrainingData(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "dataset_uri": "/app/var/data/processed/11",
        "dataset_name": "fundus-2025-clean@v3",
        "samples": 8276,
        "split": "80 / 10 / 10 stratified by grade",
        "notes": "Two camera models: Topcon (62%) and Canon (38%).",
    }
    dataset_uri: str
    dataset_name: str
    samples: int
    sample_unit: str = Field("samples", description="what a sample is, e.g. 'images'")
    sample_note: str | None = Field(None, description="e.g. 'after cleaning'")
    split: str = Field(description="e.g. '80 / 10 / 10 stratified by grade'")
    notes: str | None = Field(None, description="(markdown, editable)")


class ModelCardUpdate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "sections": {
            "summary": "Grades diabetic retinopathy from fundus photographs into 5 levels",
            "intended_use": "Screening support: flags fundus images that need review by an ophthalmologist.",
            "out_of_scope": [
                "Final diagnosis without a clinician in the loop",
                "Patients under 18 (not represented in the data)",
            ],
            "limitations": "Accuracy on Canon images is 3 points lower...",
            "ethical_considerations": "Images were de-identified before upload.",
            "licence": "Internal use only",
        },
        "training_data_notes": "Two camera models: Topcon (62%) and Canon (38%).",
    }
    sections: ModelCardSections = Field(description="full replacement")
    training_data_notes: str | None = Field(None)
