"""Planned contracts: ship screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import planned
from backend.api.schemas.base import Contract, Page
from backend.api.schemas.batch_inference import BatchInferenceSummary, BatchPrediction
from backend.api.schemas.deployment import (
    DeploymentDetail,
    DeploymentHealth,
    DeploymentSummary,
    DeploymentTraffic,
    DeploymentTryRequest,
    DeploymentTryResponse,
)
from backend.api.schemas.evaluation import (
    ConfusionMatrix,
    EvaluationMetricTile,
    EvaluationMistake,
    EvaluationReport,
    EvaluationReportSummary,
    EvaluationSlice,
    LeakageCheck,
    PerClassMetrics,
)
from backend.api.schemas.model_cards import (
    ModelCard,
    ModelCardFact,
    ModelCardSections,
    ModelCardTrainingData,
    ModelCardUpdate,
)
from backend.api.schemas.model_exports import ExportCheck, ExportFormat, ExportFormatCatalog, ExportRequest
from backend.api.schemas.models import (
    ModelVersionCreate,
    ModelVersionDetail,
    ModelVersionUpdate,
    RegisteredModel,
    RegisteredModelCreate,
    RegisteredModelSummary,
    ReproducibilityRecord,
)
from backend.api.schemas.pipelines import (
    ArtifactCategoryCount,
    ArtifactCategoryCounts,
    ArtifactEntry,
    ArtifactFile,
    ArtifactFilePreview,
    ArtifactOverview,
)

router = APIRouter()


# Hourly latency of the monitoring example (00:00 to 23:00 of the example day, India time).
LATENCY_P50_EXAMPLE: list[dict[str, Any]] = [
    {"t": "2026-12-17T18:30:00Z", "v": 36},
    {"t": "2026-12-17T19:30:00Z", "v": 35},
    {"t": "2026-12-17T20:30:00Z", "v": 34},
    {"t": "2026-12-17T21:30:00Z", "v": 34},
    {"t": "2026-12-17T22:30:00Z", "v": 35},
    {"t": "2026-12-17T23:30:00Z", "v": 37},
    {"t": "2026-12-18T00:30:00Z", "v": 38},
    {"t": "2026-12-18T01:30:00Z", "v": 39},
    {"t": "2026-12-18T02:30:00Z", "v": 40},
    {"t": "2026-12-18T03:30:00Z", "v": 41},
    {"t": "2026-12-18T04:30:00Z", "v": 40},
    {"t": "2026-12-18T05:30:00Z", "v": 39},
    {"t": "2026-12-18T06:30:00Z", "v": 40},
    {"t": "2026-12-18T07:30:00Z", "v": 41},
    {"t": "2026-12-18T08:30:00Z", "v": 47},
    {"t": "2026-12-18T09:30:00Z", "v": 42},
    {"t": "2026-12-18T10:30:00Z", "v": 40},
    {"t": "2026-12-18T11:30:00Z", "v": 39},
    {"t": "2026-12-18T12:30:00Z", "v": 38},
    {"t": "2026-12-18T13:30:00Z", "v": 37},
    {"t": "2026-12-18T14:30:00Z", "v": 37},
    {"t": "2026-12-18T15:30:00Z", "v": 36},
    {"t": "2026-12-18T16:30:00Z", "v": 36},
    {"t": "2026-12-18T17:30:00Z", "v": 38},
]

LATENCY_P95_EXAMPLE: list[dict[str, Any]] = [
    {"t": "2026-12-17T18:30:00Z", "v": 84},
    {"t": "2026-12-17T19:30:00Z", "v": 82},
    {"t": "2026-12-17T20:30:00Z", "v": 80},
    {"t": "2026-12-17T21:30:00Z", "v": 80},
    {"t": "2026-12-17T22:30:00Z", "v": 83},
    {"t": "2026-12-17T23:30:00Z", "v": 87},
    {"t": "2026-12-18T00:30:00Z", "v": 90},
    {"t": "2026-12-18T01:30:00Z", "v": 92},
    {"t": "2026-12-18T02:30:00Z", "v": 94},
    {"t": "2026-12-18T03:30:00Z", "v": 95},
    {"t": "2026-12-18T04:30:00Z", "v": 92},
    {"t": "2026-12-18T05:30:00Z", "v": 90},
    {"t": "2026-12-18T06:30:00Z", "v": 93},
    {"t": "2026-12-18T07:30:00Z", "v": 96},
    {"t": "2026-12-18T08:30:00Z", "v": 140},
    {"t": "2026-12-18T09:30:00Z", "v": 104},
    {"t": "2026-12-18T10:30:00Z", "v": 95},
    {"t": "2026-12-18T11:30:00Z", "v": 92},
    {"t": "2026-12-18T12:30:00Z", "v": 90},
    {"t": "2026-12-18T13:30:00Z", "v": 88},
    {"t": "2026-12-18T14:30:00Z", "v": 86},
    {"t": "2026-12-18T15:30:00Z", "v": 85},
    {"t": "2026-12-18T16:30:00Z", "v": 84},
    {"t": "2026-12-18T17:30:00Z", "v": 91},
]


# p95 latency per version since the rollout example started (09:40 to 11:00 India time).
ROLLOUT_BASELINE_EXAMPLE: list[dict[str, Any]] = [
    {"t": "2026-12-18T04:10:00Z", "v": 90},
    {"t": "2026-12-18T04:14:13Z", "v": 92},
    {"t": "2026-12-18T04:18:25Z", "v": 88},
    {"t": "2026-12-18T04:22:38Z", "v": 91},
    {"t": "2026-12-18T04:26:51Z", "v": 93},
    {"t": "2026-12-18T04:31:03Z", "v": 89},
    {"t": "2026-12-18T04:35:16Z", "v": 90},
    {"t": "2026-12-18T04:39:28Z", "v": 94},
    {"t": "2026-12-18T04:43:41Z", "v": 92},
    {"t": "2026-12-18T04:47:54Z", "v": 91},
    {"t": "2026-12-18T04:52:06Z", "v": 90},
    {"t": "2026-12-18T04:56:19Z", "v": 89},
    {"t": "2026-12-18T05:00:32Z", "v": 93},
    {"t": "2026-12-18T05:04:44Z", "v": 95},
    {"t": "2026-12-18T05:08:57Z", "v": 91},
    {"t": "2026-12-18T05:13:09Z", "v": 90},
    {"t": "2026-12-18T05:17:22Z", "v": 92},
    {"t": "2026-12-18T05:21:35Z", "v": 91},
    {"t": "2026-12-18T05:25:47Z", "v": 89},
    {"t": "2026-12-18T05:30:00Z", "v": 90},
]

ROLLOUT_CANDIDATE_EXAMPLE: list[dict[str, Any]] = [
    {"t": "2026-12-18T04:10:00Z", "v": 84},
    {"t": "2026-12-18T04:14:13Z", "v": 81},
    {"t": "2026-12-18T04:18:25Z", "v": 79},
    {"t": "2026-12-18T04:22:38Z", "v": 83},
    {"t": "2026-12-18T04:26:51Z", "v": 80},
    {"t": "2026-12-18T04:31:03Z", "v": 78},
    {"t": "2026-12-18T04:35:16Z", "v": 82},
    {"t": "2026-12-18T04:39:28Z", "v": 85},
    {"t": "2026-12-18T04:43:41Z", "v": 79},
    {"t": "2026-12-18T04:47:54Z", "v": 80},
    {"t": "2026-12-18T04:52:06Z", "v": 81},
    {"t": "2026-12-18T04:56:19Z", "v": 77},
    {"t": "2026-12-18T05:00:32Z", "v": 80},
    {"t": "2026-12-18T05:04:44Z", "v": 83},
    {"t": "2026-12-18T05:08:57Z", "v": 79},
    {"t": "2026-12-18T05:13:09Z", "v": 78},
    {"t": "2026-12-18T05:17:22Z", "v": 81},
    {"t": "2026-12-18T05:21:35Z", "v": 80},
    {"t": "2026-12-18T05:25:47Z", "v": 79},
    {"t": "2026-12-18T05:30:00Z", "v": 80},
]


class AlertRule(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "rule_id": "r_drift",
        "metric": "drift_psi",
        "feature": None,
        "threshold": 0.2,
        "for_minutes": 10,
        "severity": "warning",
        "enabled": True,
    }
    rule_id: str | None = Field(None, description="None when creating")
    metric: Literal["error_rate", "latency_p95_ms", "drift_psi", "drift_mmd", "replica_restart"]
    feature: str | None = Field(None, description="for drift rules; None = any input")
    threshold: float
    for_minutes: int = Field(description="condition must hold this long")
    severity: Literal["warning", "critical"]
    enabled: bool


class ClassShare(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"label": "Moderate", "reference": 0.23, "current": 0.31}
    label: str
    short_label: str | None = Field(None, description="abbreviated class name for chart axes, e.g. 'Prolif.'")
    reference: float = Field(description="share in training data, 0..1")
    current: float = Field(description="share in the window, 0..1")


class DeploymentAlert(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "alert_id": "al_91c2",
        "severity": "warning",
        "status": "resolved",
        "message": "p95 latency spike to 140 ms",
        "rule_id": "r_latency",
        "started_at": "2026-12-18T14:12:00Z",
        "resolved_at": "2026-12-18T14:21:00Z",
    }
    alert_id: str
    severity: Literal["warning", "critical", "info"]
    status: Literal["open", "resolved"]
    message: str
    rule_id: str | None = Field(None)
    started_at: datetime
    resolved_at: datetime | None = Field(None)


class DeploymentMonitoring(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "window": "24h",
        "tiles": [
            {
                "key": "requests",
                "label": "Requests",
                "value": 4812,
                "display": "4,812",
                "detail": "peak 6.1 per minute",
                "status": None,
            },
            {
                "key": "error_rate",
                "label": "Error rate",
                "value": 0.002,
                "display": "0.2%",
                "detail": "under 1%",
                "status": "good",
            },
            {
                "key": "latency_p95",
                "label": "Latency p95",
                "value": 91,
                "display": "91 ms",
                "detail": "under 200 ms",
                "status": "good",
            },
            {
                "key": "inputs_drifting",
                "label": "Inputs drifting",
                "value": 1,
                "display": "1 of 4",
                "detail": None,
                "status": "warning",
            },
        ],
        "latency_p50": LATENCY_P50_EXAMPLE,
        "latency_p95": LATENCY_P95_EXAMPLE,
        "classes": [
            {"label": "No DR", "reference": 0.5, "current": 0.44},
            {"label": "Mild", "reference": 0.13, "current": 0.12},
            {"label": "Moderate", "reference": 0.23, "current": 0.31},
            {"label": "Severe", "reference": 0.08, "current": 0.08},
            {"label": "Proliferative", "short_label": "Prolif.", "reference": 0.06, "current": 0.05},
        ],
        "drift": [
            {
                "input": "brightness",
                "measure": "psi",
                "score": 0.24,
                "status": "warning",
                "since": "2026-12-18T03:30:00Z",
            },
            {"input": "contrast", "measure": "psi", "score": 0.08, "status": "good", "since": None},
            {"input": "image size", "measure": "psi", "score": 0.02, "status": "good", "since": None},
            {"input": "embedding (512-d)", "measure": "mmd", "score": 0.031, "status": "good", "since": None},
        ],
        "banner": (
            'input drift on "brightness" (PSI 0.24) since 09:00. Images from the new Canon camera look darker than'
            " the training data."
        ),
        "banner_severity": "warning",
        "banner_link": {
            "label": "Check the Canon slice",
            "evaluation_report_id": "e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a",
            "slice": "Camera: Canon",
        },
    }
    window: str
    tiles: list[MonitoringTile]
    latency_p50: list[TimePoint]
    latency_p95: list[TimePoint]
    classes: list[ClassShare] = Field(description="empty for regression and LMs")
    drift: list[DriftRow]
    banner: str | None = Field(None, description="backend-written summary of the worst open alert")
    banner_severity: Literal["warning", "critical", "info"] | None = Field(None, description="severity of that alert")
    banner_link: MonitoringBannerLink | None = Field(None, description="where to look next, e.g. the slice it hits")


class MonitoringBannerLink(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "label": "Check the Canon slice",
        "evaluation_report_id": "e3c1a7b2-0d4e-4f61-b1a8-6f0e2d3c4b5a",
        "slice": "Camera: Canon",
    }
    label: str = Field(description="link text written by the backend")
    evaluation_report_id: str = Field(description="evaluation report to open")
    slice: str | None = Field(None, description="slice of that report the alert concerns")


class DriftRow(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "input": "brightness",
        "measure": "psi",
        "score": 0.24,
        "status": "warning",
        "since": "2026-12-18T09:00:00Z",
    }
    input: str = Field(description="feature name, e.g. 'brightness', 'embedding (512-d)'")
    measure: Literal["psi", "mmd", "ks"]
    score: float
    status: Literal["good", "warning", "critical"]
    since: datetime | None = Field(None, description="when it crossed the threshold")


class Guardrail(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "metric": "latency_p95_ms",
        "label": "Latency p95",
        "limit": 120,
        "status": "passing",
        "candidate_value": 80,
        "detail": "v4 80 ms vs limit 120 ms",
        "min_samples": None,
    }
    metric: Literal["error_rate", "latency_p95_ms", "accuracy_on_feedback"]
    label: str
    limit: float
    status: Literal["passing", "watching", "failing"]
    candidate_value: float | None = Field(None)
    detail: str = Field(description="e.g. 'v4 80 ms vs limit 120 ms', '38 labelled requests so far; needs 100'")
    min_samples: int | None = Field(None)


class MonitoringTile(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "key": "inputs_drifting",
        "label": "Inputs drifting",
        "value": 1,
        "display": "1 of 4",
        "detail": None,
        "status": "warning",
    }
    key: Literal["requests", "error_rate", "latency_p95", "inputs_drifting"]
    label: str
    value: float
    display: str = Field(description="formatted by the backend, e.g. '0.2%', '1 of 4'")
    detail: str | None = Field(None, description="e.g. 'peak 6.1 per minute', 'under 1%'")
    status: Literal["good", "warning", "critical"] | None = Field(None)


class Rollout(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "summary": {
            "rollout_id": "ro_5c2e",
            "deployment_id": "7f3a2c1e-9b44-4d2a-8f0e-2b1d6c3a9e10",
            "model_name": "retina-classifier",
            "baseline_version": 3,
            "candidate_version": 4,
            "strategy": "canary",
            "status": "running",
            "candidate_percent": 10,
            "started_at": "2026-12-18T04:10:00Z",
            "started_by": "Chethan",
            "ended_at": None,
        },
        "stages": [
            {
                "percent": 10,
                "soak_minutes": 120,
                "status": "current",
                "started_at": "2026-12-18T04:10:00Z",
                "elapsed_minutes": 80,
                "note": None,
            },
            {"percent": 25, "soak_minutes": 120, "status": "pending", "started_at": None, "note": None},
            {"percent": 50, "soak_minutes": 240, "status": "pending", "started_at": None, "note": None},
            {"percent": 100, "soak_minutes": 0, "status": "pending", "started_at": None, "note": "v3 kept 7 days"},
        ],
        "guardrails": [
            {
                "metric": "error_rate",
                "label": "Error rate",
                "limit": 0.01,
                "status": "passing",
                "candidate_value": 0.001,
                "detail": "v4 0.1% vs limit 1%",
                "min_samples": None,
            },
            {
                "metric": "latency_p95_ms",
                "label": "Latency p95",
                "limit": 120,
                "status": "passing",
                "candidate_value": 80,
                "detail": "v4 80 ms vs limit 120 ms",
                "min_samples": None,
            },
            {
                "metric": "accuracy_on_feedback",
                "label": "Accuracy on labelled feedback",
                "limit": 0.85,
                "status": "watching",
                "candidate_value": None,
                "detail": "38 labelled requests so far; needs 100",
                "min_samples": 100,
            },
        ],
        "rollback_after_minutes": 10,
        "rollback_notifies_team": True,
        "tiles": [
            {"key": "errors_baseline", "label": "Errors v3", "display": "0.2%", "detail": "9 of 4,410"},
            {"key": "errors_candidate", "label": "Errors v4", "display": "0.1%", "detail": "1 of 492"},
            {"key": "agreement", "label": "Agreement v3 ↔ v4", "display": "94%", "detail": "same grade"},
        ],
        "next_action": "promote",
        "next_percent": 25,
    }
    summary: RolloutSummary
    stages: list[RolloutStage]
    guardrails: list[Guardrail]
    rollback_after_minutes: int
    rollback_notifies_team: bool = Field(False, description="the project's members are notified on automatic rollback")
    tiles: list[RolloutComparisonTile]
    next_action: Literal["promote", "complete"] | None = Field(
        None, description="label for the promote button ('Promote to 25%')"
    )
    next_percent: int | None = Field(None)


class RolloutComparisonTile(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "key": "errors_candidate",
        "label": "Errors v4",
        "display": "0.1%",
        "detail": "1 of 492",
    }
    key: Literal["errors_baseline", "errors_candidate", "agreement"]
    label: str
    display: str
    detail: str


class RolloutCreate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "candidate_version": 4,
        "strategy": "canary",
        "stages": [
            {"percent": 10, "soak_minutes": 120},
            {"percent": 25, "soak_minutes": 120},
            {"percent": 50, "soak_minutes": 240},
            {"percent": 100, "soak_minutes": 0},
        ],
        "guardrails": [
            {"metric": "error_rate", "limit": 0.01, "min_samples": None},
            {"metric": "latency_p95_ms", "limit": 120, "min_samples": None},
            {"metric": "accuracy_on_feedback", "limit": 0.85, "min_samples": 100},
        ],
        "rollback_after_minutes": 10,
        "keep_baseline_days": 7,
    }
    candidate_version: int = Field(description="registry version of the same model")
    strategy: Literal["canary", "ab", "blue_green"]
    stages: list[RolloutCreateStagesItem] | None = Field(None)
    guardrails: list[RolloutCreateGuardrailsItem] | None = Field(None)
    rollback_after_minutes: int | None = Field(None, description="guardrail must fail this long")
    keep_baseline_days: int | None = Field(None)


class RolloutCreateGuardrailsItem(Contract):
    metric: str
    limit: float
    min_samples: int | None = Field(None)


class RolloutCreateStagesItem(Contract):
    percent: int
    soak_minutes: int


class RolloutSeries(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "metric": "latency_p95_ms",
        "baseline": ROLLOUT_BASELINE_EXAMPLE,
        "candidate": ROLLOUT_CANDIDATE_EXAMPLE,
    }
    metric: str
    baseline: list[TimePoint]
    candidate: list[TimePoint]


class RolloutStage(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "percent": 10,
        "soak_minutes": 120,
        "status": "current",
        "started_at": "2026-12-18T09:40:00Z",
        "note": None,
    }
    percent: int = Field(description="candidate traffic share, 1..100")
    soak_minutes: int = Field(description="time before the next stage")
    status: Literal["pending", "current", "done"]
    started_at: datetime | None = Field(None)
    elapsed_minutes: int | None = Field(None, description="how long the current stage has run, by the server's clock")
    note: str | None = Field(None, description="e.g. 'v3 kept 7 days' for the final stage")


class RolloutSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "rollout_id": "ro_5c2e",
        "deployment_id": "7f3a2c1e-9b44-4d2a-8f0e-2b1d6c3a9e10",
        "model_name": "retina-classifier",
        "baseline_version": 3,
        "candidate_version": 4,
        "strategy": "canary",
        "status": "running",
        "candidate_percent": 10,
        "started_at": "2026-12-18T04:10:00Z",
        "started_by": "Chethan",
        "ended_at": None,
    }
    rollout_id: str
    deployment_id: str
    model_name: str
    baseline_version: int
    candidate_version: int
    strategy: str
    status: Literal["running", "paused", "completed", "rolled_back", "failed"]
    candidate_percent: int
    started_at: datetime
    started_by: str | None = Field(None)
    ended_at: datetime | None = Field(None)


class TimePoint(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"t": "2026-12-18T14:00:00Z", "v": 140}
    t: datetime = Field(description="bucket start")
    v: float | None = Field(None)


AlertRule.model_rebuild()
ArtifactCategoryCount.model_rebuild()
ArtifactCategoryCounts.model_rebuild()
ArtifactEntry.model_rebuild()
ArtifactFile.model_rebuild()
ArtifactOverview.model_rebuild()
ArtifactFilePreview.model_rebuild()
BatchInferenceSummary.model_rebuild()
BatchPrediction.model_rebuild()
ClassShare.model_rebuild()
ConfusionMatrix.model_rebuild()
DeploymentAlert.model_rebuild()
DeploymentDetail.model_rebuild()
DeploymentHealth.model_rebuild()
DeploymentMonitoring.model_rebuild()
DeploymentSummary.model_rebuild()
DeploymentTraffic.model_rebuild()
DeploymentTryRequest.model_rebuild()
DeploymentTryResponse.model_rebuild()
DriftRow.model_rebuild()
EvaluationMetricTile.model_rebuild()
EvaluationMistake.model_rebuild()
EvaluationReport.model_rebuild()
EvaluationReportSummary.model_rebuild()
EvaluationSlice.model_rebuild()
ExportCheck.model_rebuild()
ExportFormat.model_rebuild()
ExportFormatCatalog.model_rebuild()
ExportRequest.model_rebuild()
Guardrail.model_rebuild()
LeakageCheck.model_rebuild()
ModelCard.model_rebuild()
ModelCardFact.model_rebuild()
ModelCardSections.model_rebuild()
ModelCardTrainingData.model_rebuild()
ModelCardUpdate.model_rebuild()
ModelVersionCreate.model_rebuild()
ModelVersionDetail.model_rebuild()
ModelVersionUpdate.model_rebuild()
MonitoringTile.model_rebuild()
MonitoringBannerLink.model_rebuild()
PerClassMetrics.model_rebuild()
RegisteredModel.model_rebuild()
RegisteredModelCreate.model_rebuild()
RegisteredModelSummary.model_rebuild()
ReproducibilityRecord.model_rebuild()
Rollout.model_rebuild()
RolloutComparisonTile.model_rebuild()
RolloutCreate.model_rebuild()
RolloutCreateGuardrailsItem.model_rebuild()
RolloutCreateStagesItem.model_rebuild()
RolloutSeries.model_rebuild()
RolloutStage.model_rebuild()
RolloutSummary.model_rebuild()
TimePoint.model_rebuild()

ALERTS_EXAMPLE: dict[str, Any] = {
    "items": [
        {
            "alert_id": "al_93f0",
            "severity": "warning",
            "status": "open",
            "message": "Input drift on brightness above 0.2",
            "rule_id": "r_drift",
            "started_at": "2026-12-18T03:42:00Z",
            "resolved_at": None,
        },
        {
            "alert_id": "al_91c2",
            "severity": "warning",
            "status": "resolved",
            "message": "p95 latency spike to 140 ms resolved",
            "rule_id": "r_latency",
            "started_at": "2026-12-18T08:42:00Z",
            "resolved_at": "2026-12-18T08:51:00Z",
        },
        {
            "alert_id": "al_8d17",
            "severity": "critical",
            "status": "resolved",
            "message": "Replica 2 restarted after an out-of-memory error",
            "rule_id": None,
            "started_at": "2026-12-17T16:33:00Z",
            "resolved_at": "2026-12-17T16:33:00Z",
        },
    ],
    "next_cursor": None,
}

planned(
    router,
    "GET",
    "/evaluation/reports/{report_id}/pdf",
    screen="Evaluation",
    summary="Export PDF of the report",
)
planned(
    router,
    "GET",
    "/deployment/deployments/{deployment_id}/metrics",
    screen="Monitoring",
    summary=(
        "Traffic tiles, latency series, prediction distribution and drift for a window;"
        " deployment_id 'latest' = the most recently created deployment (sidebar Monitoring row)"
    ),
    response=DeploymentMonitoring,
    query={"window": "Literal['1h','24h','7d','30d'] (default '24h')"},
)
planned(
    router,
    "GET",
    "/deployment/deployments/{deployment_id}/alerts",
    screen="Monitoring",
    summary="Alert events, open first then newest; deployment_id 'latest' = the most recent deployment",
    response=Page[DeploymentAlert],
    query={"status": "Literal['open','resolved'] (optional)", "limit": "int (default 20)", "cursor": "str (optional)"},
    example=ALERTS_EXAMPLE,
)
planned(
    router,
    "GET",
    "/deployment/deployments/{deployment_id}/alert-rules",
    screen="Monitoring",
    summary="Alert rules of a deployment (Alert Rules... dialog)",
    response=list[AlertRule],
)
planned(
    router,
    "PUT",
    "/deployment/deployments/{deployment_id}/alert-rules",
    screen="Monitoring",
    summary="Replace the alert rules",
    response=list[AlertRule],
)
planned(
    router,
    "GET",
    "/models/{model_name}/versions/{version}/card.pdf",
    screen="ModelCard",
    summary="Export PDF",
)
planned(
    router,
    "POST",
    "/deployment/deployments/{deployment_id}/rollouts",
    screen="Rollout",
    summary="Start a rollout of a candidate version onto the deployment",
    response=Rollout,
    request=RolloutCreate,
    status_code=202,
)
planned(
    router,
    "GET",
    "/deployment/deployments/{deployment_id}/rollouts",
    screen="Rollout",
    summary="Rollouts of a deployment, newest first (current one first)",
    response=Page[RolloutSummary],
    query={"limit": "int (default 20)", "cursor": "str (optional)"},
    example={"items": [RolloutSummary.EXAMPLE], "next_cursor": None},
)
planned(
    router,
    "GET",
    "/rollouts/{rollout_id}",
    screen="Rollout",
    summary="One rollout: split, stages, guardrails, comparison tiles",
    response=Rollout,
)
planned(
    router,
    "GET",
    "/rollouts/{rollout_id}/metrics",
    screen="Rollout",
    summary="Per-version latency series since the rollout started",
    response=RolloutSeries,
    query={"metric": "Literal['latency_p95_ms','latency_p50_ms','error_rate'] (default 'latency_p95_ms')"},
)
planned(
    router,
    "POST",
    "/rollouts/{rollout_id}/{action}",
    screen="Rollout",
    summary="Control: pause | resume | promote (advance to next stage now) | rollback",
    response=Rollout,
)
