"""Planned contracts: admin screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import planned
from backend.api.schemas.audit import (
    AuditActionOption,
    AuditChange,
    AuditEvent,
    AuditEventDetail,
    AuditEventPage,
    AuditFacets,
    AuditResourceTypeOption,
)
from backend.api.schemas.base import Contract
from backend.api.schemas.bundles import (
    BundleExport,
    BundleExportAccepted,
    BundleExportPreview,
    BundleExportRequest,
    BundleGroup,
    BundleItem,
    BundleItemChoice,
    BundleItemOption,
)
from backend.api.schemas.common import JobAccepted, UserRef
from backend.api.schemas.compute import (
    ComputeBackend,
    GpuSpec,
    Machine,
    MachineHardware,
    MachineUsage,
    MachineUtilizationSeries,
    QueueEntry,
    UtilizationPoint,
)
from backend.api.schemas.invites import Invite, InviteRequest
from backend.api.schemas.sdk import SdkClient, SdkInfo, SdkSnippet
from backend.api.schemas.secrets import Secret, SecretCreate, SecretRotate, SecretUpdate, SecretUseEvent

router = APIRouter()


class Assignment(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "as_3",
        "title": "Assignment 3",
        "brief": "Replace LayerNorm with RMSNorm and add rotary embeddings",
        "starting_point": "Starting from the GPT-style decoder (Block × 6) on tiny-shakespeare · CPU-friendly recipe",
        "due_at": "2027-01-09T23:59:00+05:30",
        "starter_bundle": {
            "id": "cb_12",
            "title": "Assignment 3 starter",
            "export_id": "bx_5e21c0",
            "file_name": "dl501-a3-starter.mwbundle",
            "published_at": "2026-12-12T10:00:00Z",
        },
        "gpu_quota_hours": 2.0,
        "metric": {"name": "val_loss", "label": "Val loss", "direction": "min"},
        "baseline_value": 1.62,
        "stats": {
            "total": 24,
            "submitted": 14,
            "in_progress": 7,
            "not_started": 3,
            "reminders_sent": 3,
            "best_value": 1.38,
        },
    }
    id: str
    title: str
    brief: str
    starting_point: str
    due_at: datetime
    starter_bundle: ClassroomBundle | None = Field(None)
    gpu_quota_hours: float = Field(description="per student")
    metric: AssignmentMetric
    baseline_value: float | None = Field(None, description="the starter bundle's result")
    stats: AssignmentStats


class AssignmentMetric(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"name": "val_loss", "label": "Val loss", "direction": "min"}
    name: str = Field(description="metric key in run metrics")
    label: str
    direction: Literal["min", "max"] = Field(description="'lower is better' when min")


class AssignmentResult(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "user_id": "u_51aa01",
        "name": "Ananya",
        "value": 1.38,
        "execution_id": "c1d2e3f4-0000-4000-8000-0000000000a1",
    }
    user_id: str
    name: str
    value: float
    execution_id: str


class AssignmentStats(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "total": 24,
        "submitted": 14,
        "in_progress": 7,
        "not_started": 3,
        "reminders_sent": 3,
        "best_value": 1.38,
    }
    total: int
    submitted: int
    in_progress: int
    not_started: int
    reminders_sent: int
    best_value: float | None = Field(None)


class AssignmentSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"id": "as_3", "title": "Assignment 3", "due_at": "2027-01-09T23:59:00+05:30"}
    id: str
    title: str
    due_at: datetime


class BundleImportApply(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "resolutions": {"model_graph:vit-retina": "rename"},
        "rename_to": {"model_graph:vit-retina": "vit-retina-imported"},
    }
    resolutions: dict[str, Literal["keep", "replace", "rename"]] = Field(
        description="by item key; items not listed use default_resolution"
    )
    rename_to: dict[str, str] | None = Field(None, description="optional new names for 'rename'")


class BundleImportItem(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "key": "dataset_version:fundus-2025-clean@v3",
        "kind": "dataset_version",
        "label": "fundus-2025-clean@v3",
        "status": "new",
        "existing_label": None,
        "default_resolution": "keep",
    }
    key: str
    kind: str
    label: str
    status: Literal["new", "identical", "exists_other_version", "name_clash"]
    existing_label: str | None = Field(None)
    default_resolution: Literal["keep", "replace", "rename"]


class BundleImportPreview(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "import_id": "bi_77aa10",
        "source_project_name": "Vision experiments",
        "signature_valid": True,
        "hashes_valid": True,
        "items": [
            {
                "key": "model_graph:vit-retina",
                "kind": "model_graph",
                "label": "vit-retina · rev 42",
                "status": "exists_other_version",
                "existing_label": "vit-retina · rev 40",
                "default_resolution": "keep",
            }
        ],
        "expires_at": "2026-12-19T11:00:00Z",
    }
    import_id: str
    source_project_name: str
    signature_valid: bool
    hashes_valid: bool
    items: list[BundleImportItem]
    expires_at: datetime = Field(description="the uploaded file is kept until then")


class Classroom(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "project_id": "p_9e8d7c6b5a40",
        "code": "DL 501",
        "title": "Transformers",
        "student_count": 24,
        "viewer_role": "instructor",
        "assignments": [{"id": "as_3", "title": "Assignment 3", "due_at": "2027-01-09T23:59:00+05:30"}],
    }
    project_id: str
    code: str = Field(description="e.g. 'DL 501'")
    title: str
    student_count: int
    viewer_role: Literal["instructor", "student"]
    assignments: list[AssignmentSummary]


class ClassroomBundle(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "cb_12",
        "title": "Assignment 3 starter",
        "export_id": "bx_5e21c0",
        "file_name": "dl501-a3-starter.mwbundle",
        "published_at": "2026-12-12T10:00:00Z",
    }
    id: str
    title: str
    export_id: str = Field(description="BundleExport id")
    file_name: str
    published_at: datetime


class ClassroomBundlePublish(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"export_id": "bx_5e21c0", "title": "Assignment 3 starter"}
    export_id: str
    title: str


class ComputeCostReport(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "month": "2026-12",
        "currency": "USD",
        "total": 412.0,
        "budget": 600.0,
        "basis": "GPU hours × machine rate; local machines at electricity cost.",
        "by_project": [
            {"project_id": "p_1a2b3c4d5e6f", "project_name": "Vision experiments", "amount": 214.0, "gpu_hours": 96.5},
            {"project_id": "p_2b3c4d5e6f70", "project_name": "Churn tabular", "amount": 96.0, "gpu_hours": 40.2},
            {"project_id": "p_9e8d7c6b5a40", "project_name": "Tiny GPT course", "amount": 71.0, "gpu_hours": 31.0},
            {"project_id": "p_3c4d5e6f7081", "project_name": "Sensor forecasting", "amount": 31.0, "gpu_hours": 12.4},
        ],
    }
    month: str = Field(description="YYYY-MM")
    currency: str = Field(description="ISO 4217")
    total: float
    budget: float | None = Field(None)
    basis: str = Field(description="how cost is computed, shown under the chart")
    by_project: list[ProjectCost]


class MachineRegistration(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "command": "REDIS_URL=redis://***@10.0.4.2:6379/0 MW_JOIN_TOKEN=mwj_9c… python -m backend.core.shared_memory_orchestration.runner pipeline-worker",
        "token_expires_at": "2026-12-18T12:42:00Z",
        "instructions": "Run this on the new machine from a checkout with the backend installed.",
    }
    command: str = Field(description="shell command to run on the new machine")
    token_expires_at: datetime
    instructions: str


class Plugin(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "triton-target",
        "name": "triton-target",
        "version": "0.5.0",
        "description": "Deploy models to an NVIDIA Triton inference server.",
        "kinds": ["deployment_target"],
        "source": {"type": "pip", "ref": "mw-triton"},
        "compatible": False,
        "compatibility_message": "needs plugin API ≥ 2",
        "enabled": False,
        "permissions": [{"id": "network", "detail": "Egress to the Triton server URL", "approved": False}],
        "installed_at": "2026-12-10T14:00:00Z",
        "installed_by": {"id": "u_chethan04", "name": "Chethan", "kind": "user"},
    }
    id: str
    name: str
    version: str
    description: str
    kinds: list[Literal["component", "stage", "connector", "metric", "deployment_target"]]
    source: PluginSource
    compatible: bool
    compatibility_message: str | None = Field(None, description="why it is incompatible")
    enabled: bool
    permissions: list[PluginPermission]
    installed_at: datetime
    installed_by: UserRef


class PluginCatalog(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "plugin_api_version": "1.4",
        "kinds": [
            {"id": "component", "label": "Components"},
            {"id": "stage", "label": "Stages"},
            {"id": "connector", "label": "Connectors"},
            {"id": "metric", "label": "Metrics"},
            {"id": "deployment_target", "label": "Deployment targets"},
        ],
        "items": [],
    }
    plugin_api_version: str
    kinds: list[PluginKind]
    items: list[Plugin]


class PluginInstallRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"source": "mw-medical-metrics==0.8.2"}
    source: str = Field(description="package name, wheel URL or git URL; the backend detects the type")


class PluginKind(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"id": "deployment_target", "label": "Deployment targets"}
    id: Literal["component", "stage", "connector", "metric", "deployment_target"]
    label: str = Field(description="tab label")


class PluginPermission(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"id": "network", "detail": "Fetch records from zenodo.org", "approved": True}
    id: Literal["network", "gpu", "secrets"]
    detail: str
    approved: bool


class PluginSource(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"type": "git", "ref": "github.com/example/dicom-loader"}
    type_: Literal["pip", "wheel", "git"] = Field(alias="type")
    ref: str = Field(description="package name, wheel URL or git URL")


class PluginUpdate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"enabled": True, "approve_permissions": ["network"]}
    enabled: bool | None = Field(None)
    approve_permissions: list[str] | None = Field(None, description="permission ids to approve")


class ProjectCost(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "project_id": "p_1a2b3c4d5e6f",
        "project_name": "Churn tabular",
        "amount": 96.0,
        "gpu_hours": 40.2,
    }
    project_id: str
    project_name: str
    amount: float
    gpu_hours: float


class StudentProgress(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "user_id": "u_51ab02",
        "name": "Rohan Das",
        "status": "submitted",
        "gpu_hours_used": 2.0,
        "gpu_quota_hours": 2.0,
        "metric_value": 1.52,
        "validation_errors": 1,
        "execution_id": "c1d2e3f4-0000-4000-8000-0000000000a4",
    }
    user_id: str
    name: str
    status: Literal["submitted", "in_progress", "not_started"]
    gpu_hours_used: float
    gpu_quota_hours: float
    metric_value: float | None = Field(None)
    validation_errors: int | None = Field(None, description="None when not started")
    execution_id: str | None = Field(None, description="the submitted or latest run")


class StudentProgressPage(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"items": [], "next_cursor": None, "total": 24}
    items: list[StudentProgress]
    next_cursor: str | None = Field(None)
    total: int = Field(description="for 'Showing 8 of 24'")


Assignment.model_rebuild()
AssignmentMetric.model_rebuild()
AssignmentResult.model_rebuild()
AssignmentStats.model_rebuild()
AssignmentSummary.model_rebuild()
AuditActionOption.model_rebuild()
AuditChange.model_rebuild()
AuditEvent.model_rebuild()
AuditEventDetail.model_rebuild()
AuditEventPage.model_rebuild()
AuditFacets.model_rebuild()
AuditResourceTypeOption.model_rebuild()
BundleExport.model_rebuild()
BundleExportAccepted.model_rebuild()
BundleExportPreview.model_rebuild()
BundleExportRequest.model_rebuild()
BundleGroup.model_rebuild()
BundleImportApply.model_rebuild()
BundleImportItem.model_rebuild()
BundleImportPreview.model_rebuild()
BundleItem.model_rebuild()
BundleItemChoice.model_rebuild()
BundleItemOption.model_rebuild()
Classroom.model_rebuild()
ClassroomBundle.model_rebuild()
ClassroomBundlePublish.model_rebuild()
ComputeBackend.model_rebuild()
ComputeCostReport.model_rebuild()
GpuSpec.model_rebuild()
Invite.model_rebuild()
InviteRequest.model_rebuild()
Machine.model_rebuild()
MachineHardware.model_rebuild()
MachineRegistration.model_rebuild()
MachineUsage.model_rebuild()
MachineUtilizationSeries.model_rebuild()
Plugin.model_rebuild()
PluginCatalog.model_rebuild()
PluginInstallRequest.model_rebuild()
PluginKind.model_rebuild()
PluginPermission.model_rebuild()
PluginSource.model_rebuild()
PluginUpdate.model_rebuild()
ProjectCost.model_rebuild()
QueueEntry.model_rebuild()
SdkClient.model_rebuild()
SdkInfo.model_rebuild()
SdkSnippet.model_rebuild()
Secret.model_rebuild()
SecretCreate.model_rebuild()
SecretRotate.model_rebuild()
SecretUpdate.model_rebuild()
SecretUseEvent.model_rebuild()
StudentProgress.model_rebuild()
StudentProgressPage.model_rebuild()
UtilizationPoint.model_rebuild()

CLASSROOM_STUDENTS_EXAMPLE: dict[str, Any] = {
    "items": [
        {
            "user_id": "u_ananya03",
            "name": "Ananya Rao",
            "status": "submitted",
            "gpu_hours_used": 1.4,
            "gpu_quota_hours": 2.0,
            "metric_value": 1.38,
            "validation_errors": 0,
            "execution_id": "c1d2e3f4-0000-4000-8000-0000000000a1",
        },
        {
            "user_id": "u_karthik05",
            "name": "Karthik M",
            "status": "submitted",
            "gpu_hours_used": 1.9,
            "gpu_quota_hours": 2.0,
            "metric_value": 1.41,
            "validation_errors": 0,
            "execution_id": "c1d2e3f4-0000-4000-8000-0000000000a2",
        },
        {
            "user_id": "u_fatima03",
            "name": "Fatima Khan",
            "status": "submitted",
            "gpu_hours_used": 1.1,
            "gpu_quota_hours": 2.0,
            "metric_value": 1.45,
            "validation_errors": 0,
            "execution_id": "c1d2e3f4-0000-4000-8000-0000000000a3",
        },
        {
            "user_id": "u_rohan00",
            "name": "Rohan Das",
            "status": "submitted",
            "gpu_hours_used": 2.0,
            "gpu_quota_hours": 2.0,
            "metric_value": 1.52,
            "validation_errors": 1,
            "execution_id": "c1d2e3f4-0000-4000-8000-0000000000a4",
        },
        {
            "user_id": "u_meera03",
            "name": "Meera Iyer",
            "status": "in_progress",
            "gpu_hours_used": 0.8,
            "gpu_quota_hours": 2.0,
            "metric_value": 1.66,
            "validation_errors": 2,
            "execution_id": "c1d2e3f4-0000-4000-8000-0000000000a5",
        },
        {
            "user_id": "u_joseph04",
            "name": "Joseph T",
            "status": "in_progress",
            "gpu_hours_used": 1.6,
            "gpu_quota_hours": 2.0,
            "metric_value": 1.74,
            "validation_errors": 3,
            "execution_id": "c1d2e3f4-0000-4000-8000-0000000000a6",
        },
        {
            "user_id": "u_divya00",
            "name": "Divya S",
            "status": "not_started",
            "gpu_hours_used": 0.0,
            "gpu_quota_hours": 2.0,
            "metric_value": None,
            "validation_errors": None,
            "execution_id": None,
        },
        {
            "user_id": "u_arjun05",
            "name": "Arjun P",
            "status": "not_started",
            "gpu_hours_used": 0.0,
            "gpu_quota_hours": 2.0,
            "metric_value": None,
            "validation_errors": None,
            "execution_id": None,
        },
    ],
    "next_cursor": "eyJvZmZzZXQiOjh9",
    "total": 24,
}

CLASSROOM_RESULTS_EXAMPLE: list[dict[str, Any]] = [
    {
        "user_id": "u_ananya",
        "name": "Ananya",
        "value": 1.38,
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000100",
    },
    {
        "user_id": "u_karthik",
        "name": "Karthik",
        "value": 1.41,
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000101",
    },
    {
        "user_id": "u_fatima",
        "name": "Fatima",
        "value": 1.45,
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000102",
    },
    {
        "user_id": "u_rohan",
        "name": "Rohan",
        "value": 1.52,
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000103",
    },
    {
        "user_id": "u_sana",
        "name": "Sana",
        "value": 1.55,
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000104",
    },
    {
        "user_id": "u_vikram",
        "name": "Vikram",
        "value": 1.58,
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000105",
    },
    {
        "user_id": "u_lakshmi",
        "name": "Lakshmi",
        "value": 1.6,
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000106",
    },
    {
        "user_id": "u_nikhil",
        "name": "Nikhil",
        "value": 1.63,
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000107",
    },
    {
        "user_id": "u_priya",
        "name": "Priya",
        "value": 1.67,
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000108",
    },
    {
        "user_id": "u_omar",
        "name": "Omar",
        "value": 1.71,
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000109",
    },
]

PLUGINS_EXAMPLE: dict[str, Any] = {
    **PluginCatalog.EXAMPLE,
    "items": [
        {
            **Plugin.EXAMPLE,
            "id": "pl_acme00",
            "name": "acme-layers",
            "version": "0.3.1",
            "description": "Gated MLP, RMSNorm v2 and rotary embedding blocks for Model Studio.",
            "kinds": ["component"],
            "source": {"type": "pip", "ref": "acme-layers"},
            "compatible": True,
            "compatibility_message": None,
            "enabled": True,
            "permissions": [],
        },
        {
            **Plugin.EXAMPLE,
            "id": "pl_zeno05",
            "name": "zenodo-connector",
            "version": "1.0.0",
            "description": "Import datasets from Zenodo records by DOI.",
            "kinds": ["connector"],
            "source": {"type": "pip", "ref": "acme-zenodo"},
            "compatible": True,
            "compatibility_message": None,
            "enabled": True,
            "permissions": [{"id": "network", "detail": "Fetch records from zenodo.org", "approved": True}],
        },
        {
            **Plugin.EXAMPLE,
            "id": "pl_medi02",
            "name": "medical-metrics",
            "version": "0.8.2",
            "description": "Quadratic kappa, sensitivity at fixed specificity, AUROC per class.",
            "kinds": ["metric"],
            "source": {"type": "pip", "ref": "mw-medical-metrics"},
            "compatible": True,
            "compatibility_message": None,
            "enabled": True,
            "permissions": [],
        },
        {
            **Plugin.EXAMPLE,
            "id": "pl_dico06",
            "name": "dicom-loader",
            "version": "0.2.0",
            "description": "Read DICOM series into image datasets with windowing.",
            "kinds": ["stage", "connector"],
            "source": {"type": "git", "ref": "github.com/example/dicom-loader"},
            "compatible": True,
            "compatibility_message": None,
            "enabled": False,
            "permissions": [],
        },
        {**Plugin.EXAMPLE, "permissions": []},
    ],
}

planned(
    router,
    "POST",
    "/compute/machines/registrations",
    screen="Compute",
    summary="'Register Machine…': returns the command a new machine runs to join the shared worker queue.",
    response=MachineRegistration,
    status_code=201,
)
planned(
    router,
    "GET",
    "/compute/costs",
    screen="Compute",
    summary="This month's compute cost by project, against the workspace budget.",
    response=ComputeCostReport,
    query={"month": "str - YYYY-MM, default current month"},
)
planned(
    router,
    "GET",
    "/plugins",
    screen="Plugins",
    summary="Installed plugins, the platform plugin API version and the plugin kinds (the filter tabs).",
    response=PluginCatalog,
    example=PLUGINS_EXAMPLE,
)
planned(
    router,
    "POST",
    "/plugins",
    screen="Plugins",
    summary="'Install from Package…': a package name, wheel URL or git URL.",
    response=JobAccepted,
    request=PluginInstallRequest,
    status_code=202,
)
planned(
    router,
    "PATCH",
    "/plugins/{plugin_id}",
    screen="Plugins",
    summary="Enable or disable a plugin, and approve the permissions its manifest asks for.",
    response=Plugin,
    request=PluginUpdate,
)
planned(
    router,
    "POST",
    "/bundles/imports",
    screen="Bundle",
    summary="'Import': upload a bundle and get the preview (signature check plus new, other-version and clashing items).",
    response=BundleImportPreview,
    status_code=201,
)
planned(
    router,
    "POST",
    "/bundles/imports/{import_id}/apply",
    screen="Bundle",
    summary="Apply the import with a keep, replace or rename choice for each item.",
    response=JobAccepted,
    request=BundleImportApply,
    status_code=202,
)
planned(
    router,
    "GET",
    "/classroom",
    screen="Classroom",
    summary="The course in X-Project-Id: title, code, student count, the caller's role and the assignments (tabs).",
    response=Classroom,
)
planned(
    router,
    "GET",
    "/classroom/assignments/{assignment_id}",
    screen="Classroom",
    summary="An assignment with its brief, due date, starter bundle, quota, metric, baseline and status counts.",
    response=Assignment,
)
planned(
    router,
    "GET",
    "/classroom/assignments/{assignment_id}/students",
    screen="Classroom",
    summary="Students' progress, sorted.",
    response=StudentProgressPage,
    example=CLASSROOM_STUDENTS_EXAMPLE,
    query={
        "limit": "int - default 8, max 200",
        "cursor": "str",
        "sort": "Literal['status','name','metric','gpu_hours'] - default status",
    },
)
planned(
    router,
    "GET",
    "/classroom/assignments/{assignment_id}/results",
    screen="Classroom",
    summary="Final metric of every submitted run, best first, for the chart.",
    response=list[AssignmentResult],
    example=CLASSROOM_RESULTS_EXAMPLE,
    query={"limit": "int - default 10"},
)
planned(
    router,
    "GET",
    "/classroom/bundles",
    screen="Classroom",
    summary="Bundles published to the course (Bundles tab).",
    response=list[ClassroomBundle],
)
planned(
    router,
    "POST",
    "/classroom/bundles",
    screen="Classroom",
    summary="'Publish Bundle…': make a finished export available to the students.",
    response=ClassroomBundle,
    request=ClassroomBundlePublish,
    status_code=201,
)
