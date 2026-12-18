"""Planned contracts: admin screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import Contract, Page, planned
from backend.api.planned.common import JobAccepted, UserRef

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


class AuditActionOption(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"id": "role_changed", "label": "changed role"}
    id: Literal[
        "sign_in",
        "token_created",
        "token_revoked",
        "user_created",
        "role_changed",
        "user_disabled",
        "invite_sent",
        "member_added",
        "member_removed",
        "project_created",
        "project_deleted",
        "secret_created",
        "secret_updated",
        "secret_rotated",
        "secret_deleted",
        "plugin_installed",
        "plugin_enabled",
        "plugin_disabled",
        "dataset_imported",
        "dataset_deleted",
        "run_started",
        "run_stopped",
        "run_deleted",
        "model_promoted",
        "deployment_created",
        "deployment_deleted",
        "bundle_exported",
        "bundle_imported",
        "resource_deleted",
    ]
    label: str = Field(description="text of the action chip")


class AuditChange(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"before": "viewer", "after": "developer"}
    before: str | None = Field(None)
    after: str | None = Field(None)


class AuditEvent(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "ae_000482",
        "at": "2026-12-18T10:05:12Z",
        "actor": {"id": "u_chethan04", "name": "Chethan", "kind": "user"},
        "action": "secret_rotated",
        "resource_type": "secret",
        "resource_id": "S3_SECRET_ACCESS_KEY",
        "resource_label": "S3_SECRET_ACCESS_KEY",
        "summary": "S3_SECRET_ACCESS_KEY",
        "project_id": "p_1a2b3c4d5e6f",
        "ip": "10.0.4.17",
        "client": "web",
        "outcome": "success",
    }
    id: str
    at: datetime
    actor: UserRef = Field(description="kind 'system' for scheduled or worker actions")
    action: str = Field(description="AuditAction id")
    resource_type: str = Field(description="AuditResourceType id")
    resource_id: str
    resource_label: str
    summary: str = Field(description="the 'Resource' column text, e.g. 'Ravi: viewer → developer'")
    project_id: str | None = Field(None)
    ip: str | None = Field(None)
    client: str = Field(description="e.g. 'web', 'CLI 0.4.1', 'SDK 0.4.1', 'worker lab-server-2', 'api'")
    outcome: Literal["success", "denied", "failed"]


class AuditEventDetail(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "event": {
            "id": "ae_000482",
            "at": "2026-12-18T10:05:12Z",
            "actor": {"id": "u_chethan04", "name": "Chethan", "kind": "user"},
            "action": "secret_rotated",
            "resource_type": "secret",
            "resource_id": "S3_SECRET_ACCESS_KEY",
            "resource_label": "S3_SECRET_ACCESS_KEY",
            "summary": "S3_SECRET_ACCESS_KEY",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": "10.0.4.17",
            "client": "web",
            "outcome": "success",
        },
        "request_id": "req_7f9e2c",
        "changes": {},
        "context": {"rotation": "manual"},
    }
    event: AuditEvent
    request_id: str | None = Field(None)
    changes: dict[str, AuditChange] = Field(description="field → before/after, empty for actions without a diff")
    context: dict[str, str] = Field(description="extra facts, e.g. replicas, size")


class AuditEventPage(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "items": [
            {
                "id": "ae_000482",
                "at": "2026-12-18T10:05:12Z",
                "actor": {"id": "u_chethan04", "name": "Chethan", "kind": "user"},
                "action": "secret_rotated",
                "resource_type": "secret",
                "resource_id": "S3_SECRET_ACCESS_KEY",
                "resource_label": "S3_SECRET_ACCESS_KEY",
                "summary": "S3_SECRET_ACCESS_KEY",
                "project_id": "p_1a2b3c4d5e6f",
                "ip": "10.0.4.17",
                "client": "web",
                "outcome": "success",
            }
        ],
        "next_cursor": "eyJhdCI6IjIwMjYtMTItMThUMTA6MDU6MTJaIn0",
        "total": 48,
    }
    items: list[AuditEvent]
    next_cursor: str | None = Field(None)
    total: int = Field(description="events matching the filters (for 'Showing 1–12 of 48')")


class AuditFacets(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "actions": [
            {"id": "model_promoted", "label": "promoted model"},
            {"id": "deployment_created", "label": "deployed"},
            {"id": "secret_rotated", "label": "rotated secret"},
            {"id": "role_changed", "label": "changed role"},
            {"id": "run_stopped", "label": "stopped run"},
            {"id": "bundle_exported", "label": "exported bundle"},
            {"id": "token_created", "label": "created token"},
            {"id": "dataset_deleted", "label": "deleted"},
            {"id": "resource_deleted", "label": "deleted"},
        ],
        "resource_types": [
            {"id": "model", "label": "Models"},
            {"id": "deployment", "label": "Deployments"},
            {"id": "secret", "label": "Secrets"},
            {"id": "user", "label": "People"},
            {"id": "run", "label": "Runs"},
            {"id": "bundle", "label": "Bundles"},
            {"id": "token", "label": "Tokens"},
            {"id": "dataset", "label": "Datasets"},
        ],
        "retention_days": 365,
    }
    actions: list[AuditActionOption]
    resource_types: list[AuditResourceTypeOption]
    retention_days: int


class AuditResourceTypeOption(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"id": "run", "label": "Runs"}
    id: Literal[
        "user",
        "token",
        "invite",
        "project",
        "secret",
        "plugin",
        "dataset",
        "run",
        "model",
        "deployment",
        "bundle",
        "machine",
    ]
    label: str


class BundleExport(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "bx_5e21c0",
        "project_id": "p_1a2b3c4d5e6f",
        "status": "ready",
        "file_name": "vision-experiments.mwbundle",
        "size_bytes": 2254857830,
        "sha256": "9f2c…e1",
        "created_at": "2026-12-18T11:00:00Z",
        "created_by": {"id": "u_chethan04", "name": "Chethan", "kind": "user"},
        "error": None,
    }
    id: str
    project_id: str
    status: Literal["building", "ready", "failed"]
    file_name: str
    size_bytes: int | None = Field(None)
    sha256: str | None = Field(None)
    created_at: datetime
    created_by: UserRef
    error: str | None = Field(None)


class BundleExportAccepted(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"job_id": "8d2f1c3a-1111-4a2b-9c3d-4e5f6a7b8c9d", "export_id": "bx_5e21c0"}
    job_id: str
    export_id: str


class BundleExportPreview(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "project_id": "p_1a2b3c4d5e6f",
        "file_name": "vision-experiments.mwbundle",
        "groups": [
            {
                "kind": "model_graph",
                "label": "Model graphs",
                "count": 2,
                "size_bytes": 24576,
                "included": True,
                "items": [
                    {
                        "key": "model_graph:vit-retina",
                        "kind": "model_graph",
                        "id": "vit-retina",
                        "label": "vit-retina · rev 42",
                        "size_bytes": 14336,
                        "included": True,
                        "options": [],
                        "option": None,
                    },
                    {
                        "key": "model_graph:resnet18-retina",
                        "kind": "model_graph",
                        "id": "resnet18-retina",
                        "label": "resnet18-retina · rev 9",
                        "size_bytes": 10240,
                        "included": True,
                        "options": [],
                        "option": None,
                    },
                ],
            },
            {
                "kind": "training_recipe",
                "label": "Training recipes",
                "count": 2,
                "size_bytes": 6144,
                "included": True,
                "items": [],
            },
            {
                "kind": "dataset_version",
                "label": "Dataset versions",
                "count": 1,
                "size_bytes": 1985000000,
                "included": True,
                "items": [
                    {
                        "key": "dataset_version:fundus-2025-clean@v3",
                        "kind": "dataset_version",
                        "id": "fundus-2025-clean@v3",
                        "label": "fundus-2025-clean@v3",
                        "size_bytes": 1985000000,
                        "included": True,
                        "options": [
                            {"id": "full", "label": "Full data"},
                            {"id": "metadata_only", "label": "Metadata only"},
                        ],
                        "option": "metadata_only",
                    }
                ],
            },
            {
                "kind": "run_record",
                "label": "Run records",
                "count": 12,
                "size_bytes": 3250586,
                "included": True,
                "items": [],
            },
            {"kind": "model", "label": "Models", "count": 4, "size_bytes": 220200960, "included": True, "items": []},
            {
                "kind": "comments",
                "label": "Comments and notes",
                "count": None,
                "size_bytes": 49152,
                "included": False,
                "items": [],
            },
        ],
        "excluded": ["Secrets are never included"],
        "total_size_bytes": 2208482266,
    }
    project_id: str
    file_name: str = Field(description="suggested name, e.g. vision-experiments.mwbundle")
    groups: list[BundleGroup]
    excluded: list[str] = Field(description="notes on what is never included")
    total_size_bytes: int = Field(description="size with the default choices")


class BundleExportRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "file_name": "vision-experiments.mwbundle",
        "groups": ["model_graph", "training_recipe", "dataset_version", "run_record", "model"],
        "items": [{"key": "dataset_version:fundus-2025-clean@v3", "included": True, "option": "metadata_only"}],
    }
    file_name: str | None = Field(None)
    groups: list[str] = Field(description="group kinds to include")
    items: list[BundleItemChoice] = Field(description="per-item overrides; items not listed follow their group")


class BundleGroup(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "kind": "model_graph",
        "label": "Model graphs",
        "count": 2,
        "size_bytes": 24576,
        "included": True,
        "items": [],
    }
    kind: Literal["model_graph", "training_recipe", "dataset_version", "run_record", "model", "comments"]
    label: str
    count: int | None = Field(None, description="how many items the group holds; null for one-piece groups (comments)")
    size_bytes: int
    included: bool = Field(description="default choice")
    items: list[BundleItem] = Field(description="empty for groups exported as a whole (e.g. comments)")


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


class BundleItem(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "key": "dataset_version:fundus-2025-clean@v3",
        "kind": "dataset_version",
        "id": "fundus-2025-clean@v3",
        "label": "fundus-2025-clean@v3",
        "size_bytes": 1932735283,
        "included": True,
        "options": [{"id": "full", "label": "Full data"}, {"id": "metadata_only", "label": "Metadata only"}],
        "option": "metadata_only",
    }
    key: str = Field(description="'<kind>:<id>', unique in the bundle")
    kind: str = Field(description="BundleGroup kind")
    id: str
    label: str = Field(description="e.g. 'vit-retina · rev 42'")
    size_bytes: int
    included: bool
    options: list[BundleItemOption] = Field(description="empty when there is no choice")
    option: str | None = Field(None, description="chosen option id")


class BundleItemChoice(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"key": "model_graph:resnet18-retina", "included": False, "option": None}
    key: str
    included: bool
    option: str | None = Field(None)


class BundleItemOption(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"id": "metadata_only", "label": "Metadata only"}
    id: str
    label: str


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


class ComputeBackend(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "ray",
        "label": "Ray cluster",
        "description": "Run steps on a Ray cluster.",
        "state": "coming_soon",
    }
    id: str = Field(description="e.g. local, shared_memory, ray")
    label: str
    description: str
    state: Literal["active", "available", "coming_soon"]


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


class GpuSpec(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"name": "NVIDIA GeForce RTX 4090", "memory_gb": 24.0}
    name: str
    memory_gb: float


class Invite(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "inv_8a1f02",
        "email": "li@lab.example",
        "role": "developer",
        "status": "pending",
        "invited_by": {"id": "u_chethan04", "name": "Chethan", "kind": "user"},
        "sent_at": "2026-12-16T10:00:00Z",
        "expires_at": "2026-12-30T10:00:00Z",
        "accept_url": None,
    }
    id: str
    email: str
    role: Literal["viewer", "developer", "maintainer", "admin"]
    status: Literal["pending", "accepted", "cancelled", "expired"]
    invited_by: UserRef
    sent_at: datetime
    expires_at: datetime
    accept_url: str | None = Field(None, description="only in the POST/resend response, once")


class InviteRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"email": "li@lab.example", "role": "developer"}
    email: str = Field(description="email address")
    role: Literal["viewer", "developer", "maintainer", "admin"] = Field(description="default viewer")


class Machine(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "lab-server-2",
        "name": "lab-server-2",
        "status": "online",
        "last_heartbeat_at": "2026-12-18T11:42:05Z",
        "hardware": {
            "cpu_count": 64,
            "memory_gb": 512.0,
            "gpus": [
                {"name": "NVIDIA A100 80GB", "memory_gb": 80.0},
                {"name": "NVIDIA A100 80GB", "memory_gb": 80.0},
                {"name": "NVIDIA A100 80GB", "memory_gb": 80.0},
                {"name": "NVIDIA A100 80GB", "memory_gb": 80.0},
            ],
        },
        "usage": {"cpu_percent": 31.0, "memory_percent": 44.0, "gpu_percent": 63.0, "vram_percent": 55.0},
        "worker_count": 2,
        "active_steps": 1,
    }
    id: str = Field(description="machine_id (hostname by default)")
    name: str
    status: Literal["online", "lost"]
    last_heartbeat_at: datetime
    hardware: MachineHardware
    usage: MachineUsage | None = Field(None, description="None when lost")
    worker_count: int = Field(description="workers on this machine (1 in local mode)")
    active_steps: int


class MachineHardware(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "cpu_count": 16,
        "memory_gb": 64.0,
        "gpus": [{"name": "NVIDIA GeForce RTX 4090", "memory_gb": 24.0}],
    }
    cpu_count: int | None = Field(None, description="None if the lost machine never reported it")
    memory_gb: float | None = Field(None)
    gpus: list[GpuSpec]


class MachineRegistration(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "command": "REDIS_URL=redis://***@10.0.4.2:6379/0 MW_JOIN_TOKEN=mwj_9c… python -m backend.core.shared_memory_orchestration.runner pipeline-worker",
        "token_expires_at": "2026-12-18T12:42:00Z",
        "instructions": "Run this on the new machine from a checkout with the backend installed.",
    }
    command: str = Field(description="shell command to run on the new machine")
    token_expires_at: datetime
    instructions: str


class MachineUsage(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "cpu_percent": 12.0,
        "memory_percent": 36.0,
        "gpu_percent": None,
        "vram_percent": None,
    }
    cpu_percent: float
    memory_percent: float
    gpu_percent: float | None = Field(None, description="None = no GPU")
    vram_percent: float | None = Field(None)


class MachineUtilizationSeries(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "machine_id": "workstation",
        "name": "workstation",
        "metric": "gpu",
        "points": [{"t": "2026-12-17T12:00:00Z", "value": 10.0}, {"t": "2026-12-17T12:05:00Z", "value": 8.0}],
    }
    machine_id: str
    name: str
    metric: Literal["gpu", "cpu", "memory", "vram"]
    points: list[UtilizationPoint]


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


class QueueEntry(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "job_id": "5b0e6a52-7d6c-4c1e-9a43-0d7e2b8f1a10",
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000012",
        "node_id": "training_1",
        "label": "Run #12 · training",
        "job_type": "training",
        "project_id": "p_1a2b3c4d5e6f",
        "project_name": "Vision experiments",
        "state": "running",
        "machine_id": "workstation",
        "reserved_memory_gb": 18.0,
        "queued_at": "2026-12-18T09:10:00Z",
    }
    job_id: str
    execution_id: str
    node_id: str
    label: str = Field(description="e.g. 'Run #12 · training'")
    job_type: str = Field(description="JobType value")
    project_id: str
    project_name: str
    state: Literal["running", "waiting_for_memory", "queued", "paused"]
    machine_id: str | None = Field(None, description="None until placed")
    reserved_memory_gb: float
    queued_at: datetime


class SdkClient(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "rest",
        "label": "REST",
        "package": None,
        "version": None,
        "install": None,
        "snippets": [
            {
                "title": "List runs",
                "language": "shell",
                "code": 'curl -H "Authorization: Bearer $MW_TOKEN" -H "X-Project-Id: p_1a2b3c4d5e6f" http://localhost:8000/api/v1/pipelines/executions',
            }
        ],
    }
    id: Literal["python", "cli", "rest"]
    label: str
    package: str | None = Field(None)
    version: str | None = Field(None, description="None if not published/installed")
    install: str | None = Field(None, description="install command or note")
    snippets: list[SdkSnippet]


class SdkInfo(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "project_id": "vision-experiments",
        "project_name": "Vision experiments",
        "base_url": "http://localhost:8000/api/v1",
        "openapi_url": "http://localhost:8000/openapi.json",
        "docs_url": "http://localhost:8000/docs",
        "token_env_var": "NF_TOKEN",
        "clients": [
            {
                "id": "python",
                "label": "Python SDK",
                "package": "modelwright-sdk",
                "version": "0.4.1",
                "install": "pip install modelwright-sdk",
                "snippets": [
                    {
                        "title": "Install and log in",
                        "language": "python",
                        "code": 'pip install modelwright-sdk\n\nimport os\nimport modelwright as mw\nmw.login(token=os.environ["NF_TOKEN"],\n         url="http://localhost:8000")',
                    },
                    {
                        "title": "Open the project and run a pipeline",
                        "language": "python",
                        "code": 'project = mw.Project("vision-experiments")\nrun = project.pipelines["retina-finetune"].run(\n    overrides={"training.epochs": 20},\n)\nprint(run.id, run.status)',
                    },
                    {
                        "title": "Stream metrics while it trains",
                        "language": "python",
                        "code": 'for event in run.stream():\n    if event.kind == "metric":\n        print(event.step, event.values["val_acc"])\nrun.wait()',
                    },
                    {
                        "title": "Pull the trained model",
                        "language": "python",
                        "code": 'model = project.models["retina-classifier"].latest()\nmodel.download("./models/retina-v3")\nprint(model.metrics["accuracy"])  # 0.903',
                    },
                ],
            },
            {
                "id": "cli",
                "label": "CLI",
                "package": "mw",
                "version": "0.4.1",
                "install": "installed with the SDK",
                "snippets": [
                    {
                        "title": "Same steps from the CLI",
                        "language": "shell",
                        "code": "mw login --url http://localhost:8000          # reads NF_TOKEN\nmw run retina-finetune --project vision-experiments --set training.epochs=20\nmw logs -f run-12                              # follow the logs\nmw models pull retina-classifier@latest -o ./models/retina-v3",
                    },
                ],
            },
            SdkClient.EXAMPLE,
        ],
    }
    project_id: str
    project_name: str
    base_url: str
    openapi_url: str
    docs_url: str | None = Field(None, description="None when interactive docs are off")
    token_env_var: str = Field(description="env var the SDK reads the token from")
    clients: list[SdkClient] = Field(description="the tabs")


class SdkSnippet(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "title": "Stream metrics while it trains",
        "language": "python",
        "code": 'for event in run.stream():\n    if event.kind == "metric":\n        print(event.step, event.values["val_acc"])\nrun.wait()',
    }
    title: str
    language: Literal["python", "shell", "http"]
    code: str


class Secret(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "S3_SECRET_ACCESS_KEY",
        "scope": "project",
        "execution_id": None,
        "scope_label": "Project",
        "stages": ["storage"],
        "created_by": {"id": "u_chethan04", "name": "Chethan", "kind": "user"},
        "created_at": "2026-06-23T09:00:00Z",
        "rotated_at": "2026-06-23T09:00:00Z",
        "rotation_policy_days": 180,
        "rotation_due_at": "2026-12-20T09:00:00Z",
        "rotation_state": "due_soon",
    }
    name: str
    scope: Literal["project", "run"]
    execution_id: str | None = Field(None, description="set when scope is run")
    scope_label: str = Field(description="e.g. 'Project', 'Run #12 only'")
    stages: list[str] = Field(description="stage ids from GET /pipelines/stages")
    created_by: UserRef
    created_at: datetime
    rotated_at: datetime
    rotation_policy_days: int | None = Field(None, description="None = no policy")
    rotation_due_at: datetime | None = Field(None)
    rotation_state: Literal["ok", "due_soon", "overdue", "no_policy"]


class SecretCreate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "KAGGLE_KEY",
        "value": "<pasted value>",
        "scope": "project",
        "execution_id": None,
        "stages": ["data_collection"],
    }
    name: str = Field(description="upper-case env-style name")
    value: str = Field(description="write-only")
    scope: Literal["project", "run"] = Field(description="default project")
    execution_id: str | None = Field(None, description="required when scope is run")
    stages: list[str] = Field(description="at least one stage id")


class SecretRotate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"value": "<new value>"}
    value: str = Field(description="the new value, write-only")


class SecretUpdate(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"stages": ["data_collection", "finetuning"]}
    scope: Literal["project", "run"] | None = Field(None)
    execution_id: str | None = Field(None)
    stages: list[str] | None = Field(None)


class SecretUseEvent(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "su_01",
        "name": "HF_TOKEN",
        "outcome": "denied",
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000012",
        "stage": "deployment",
        "description": "Access denied to deployment stage",
        "at": "2026-12-17T10:00:00+05:30",
    }
    id: str
    name: str = Field(description="secret name")
    outcome: Literal["read", "denied"]
    execution_id: str | None = Field(None)
    stage: str | None = Field(None, description="stage id")
    description: str = Field(description="e.g. 'Read by run #12 · fine-tuning'")
    at: datetime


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


class UtilizationPoint(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"t": "2026-12-18T11:40:00Z", "value": 87.0}
    t: datetime
    value: float = Field(description="percent")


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

COMPUTE_MACHINES_EXAMPLE: list[dict[str, Any]] = [
    {
        "id": "workstation",
        "name": "workstation",
        "status": "online",
        "last_heartbeat_at": "2026-12-18T11:42:05+05:30",
        "hardware": {"cpu_count": 16, "memory_gb": 64.0, "gpus": [{"name": "RTX 4090", "memory_gb": 24.0}]},
        "usage": {"cpu_percent": 42.0, "memory_percent": 58.0, "gpu_percent": 87.0, "vram_percent": 71.0},
        "worker_count": 1,
        "active_steps": 1,
    },
    {
        "id": "lab-server-2",
        "name": "lab-server-2",
        "status": "online",
        "last_heartbeat_at": "2026-12-18T11:42:05+05:30",
        "hardware": {
            "cpu_count": 64,
            "memory_gb": 512.0,
            "gpus": [
                {"name": "A100", "memory_gb": 80.0},
                {"name": "A100", "memory_gb": 80.0},
                {"name": "A100", "memory_gb": 80.0},
                {"name": "A100", "memory_gb": 80.0},
            ],
        },
        "usage": {"cpu_percent": 31.0, "memory_percent": 44.0, "gpu_percent": 63.0, "vram_percent": 55.0},
        "worker_count": 2,
        "active_steps": 1,
    },
    {
        "id": "laptop",
        "name": "laptop",
        "status": "online",
        "last_heartbeat_at": "2026-12-18T11:42:05+05:30",
        "hardware": {"cpu_count": 8, "memory_gb": 16.0, "gpus": []},
        "usage": {"cpu_percent": 12.0, "memory_percent": 36.0, "gpu_percent": None, "vram_percent": None},
        "worker_count": 1,
        "active_steps": 0,
    },
    {
        "id": "lab-server-3",
        "name": "lab-server-3",
        "status": "lost",
        "last_heartbeat_at": "2026-12-18T11:36:00+05:30",
        "hardware": {
            "cpu_count": None,
            "memory_gb": None,
            "gpus": [{"name": "A100", "memory_gb": 40.0}, {"name": "A100", "memory_gb": 40.0}],
        },
        "usage": None,
        "worker_count": 0,
        "active_steps": 0,
    },
]

COMPUTE_UTILIZATION_EXAMPLE: list[dict[str, Any]] = [
    {
        "machine_id": "workstation",
        "name": "workstation",
        "metric": "gpu",
        "points": [
            {"t": "2026-12-17T00:00:00+05:30", "value": 10.0},
            {"t": "2026-12-17T01:00:00+05:30", "value": 8.0},
            {"t": "2026-12-17T02:00:00+05:30", "value": 6.0},
            {"t": "2026-12-17T03:00:00+05:30", "value": 5.0},
            {"t": "2026-12-17T04:00:00+05:30", "value": 5.0},
            {"t": "2026-12-17T05:00:00+05:30", "value": 6.0},
            {"t": "2026-12-17T06:00:00+05:30", "value": 30.0},
            {"t": "2026-12-17T07:00:00+05:30", "value": 72.0},
            {"t": "2026-12-17T08:00:00+05:30", "value": 88.0},
            {"t": "2026-12-17T09:00:00+05:30", "value": 91.0},
            {"t": "2026-12-17T10:00:00+05:30", "value": 85.0},
            {"t": "2026-12-17T11:00:00+05:30", "value": 80.0},
            {"t": "2026-12-17T12:00:00+05:30", "value": 86.0},
            {"t": "2026-12-17T13:00:00+05:30", "value": 90.0},
            {"t": "2026-12-17T14:00:00+05:30", "value": 92.0},
            {"t": "2026-12-17T15:00:00+05:30", "value": 88.0},
            {"t": "2026-12-17T16:00:00+05:30", "value": 70.0},
            {"t": "2026-12-17T17:00:00+05:30", "value": 40.0},
            {"t": "2026-12-17T18:00:00+05:30", "value": 35.0},
            {"t": "2026-12-17T19:00:00+05:30", "value": 60.0},
            {"t": "2026-12-17T20:00:00+05:30", "value": 82.0},
            {"t": "2026-12-17T21:00:00+05:30", "value": 87.0},
            {"t": "2026-12-17T22:00:00+05:30", "value": 85.0},
            {"t": "2026-12-17T23:00:00+05:30", "value": 87.0},
        ],
    },
    {
        "machine_id": "lab-server-2",
        "name": "lab-server-2",
        "metric": "gpu",
        "points": [
            {"t": "2026-12-17T00:00:00+05:30", "value": 55.0},
            {"t": "2026-12-17T01:00:00+05:30", "value": 60.0},
            {"t": "2026-12-17T02:00:00+05:30", "value": 62.0},
            {"t": "2026-12-17T03:00:00+05:30", "value": 58.0},
            {"t": "2026-12-17T04:00:00+05:30", "value": 57.0},
            {"t": "2026-12-17T05:00:00+05:30", "value": 60.0},
            {"t": "2026-12-17T06:00:00+05:30", "value": 63.0},
            {"t": "2026-12-17T07:00:00+05:30", "value": 64.0},
            {"t": "2026-12-17T08:00:00+05:30", "value": 60.0},
            {"t": "2026-12-17T09:00:00+05:30", "value": 58.0},
            {"t": "2026-12-17T10:00:00+05:30", "value": 55.0},
            {"t": "2026-12-17T11:00:00+05:30", "value": 50.0},
            {"t": "2026-12-17T12:00:00+05:30", "value": 48.0},
            {"t": "2026-12-17T13:00:00+05:30", "value": 52.0},
            {"t": "2026-12-17T14:00:00+05:30", "value": 60.0},
            {"t": "2026-12-17T15:00:00+05:30", "value": 66.0},
            {"t": "2026-12-17T16:00:00+05:30", "value": 70.0},
            {"t": "2026-12-17T17:00:00+05:30", "value": 68.0},
            {"t": "2026-12-17T18:00:00+05:30", "value": 65.0},
            {"t": "2026-12-17T19:00:00+05:30", "value": 63.0},
            {"t": "2026-12-17T20:00:00+05:30", "value": 60.0},
            {"t": "2026-12-17T21:00:00+05:30", "value": 62.0},
            {"t": "2026-12-17T22:00:00+05:30", "value": 64.0},
            {"t": "2026-12-17T23:00:00+05:30", "value": 63.0},
        ],
    },
]

COMPUTE_QUEUE_EXAMPLE: list[dict[str, Any]] = [
    QueueEntry.EXAMPLE,
    {
        **QueueEntry.EXAMPLE,
        "job_id": "5b0e6a52-7d6c-4c1e-9a43-0d7e2b8f1a11",
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000412",
        "node_id": "batch_inference_1",
        "label": "batch-0412 · inference",
        "job_type": "batch_inference",
        "machine_id": "lab-server-2",
        "reserved_memory_gb": 6.0,
    },
    {
        **QueueEntry.EXAMPLE,
        "job_id": "5b0e6a52-7d6c-4c1e-9a43-0d7e2b8f1a12",
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000519",
        "node_id": "training_1",
        "label": "Sweep trial 19",
        "state": "waiting_for_memory",
        "machine_id": None,
        "reserved_memory_gb": 20.0,
    },
    {
        **QueueEntry.EXAMPLE,
        "job_id": "5b0e6a52-7d6c-4c1e-9a43-0d7e2b8f1a13",
        "execution_id": "c1d2e3f4-0000-4000-8000-000000000604",
        "node_id": "evaluation_1",
        "label": "Run #4 · evaluation",
        "job_type": "evaluation",
        "project_id": "p_2b3c4d5e6f70",
        "project_name": "Churn tabular",
        "state": "queued",
        "machine_id": None,
        "reserved_memory_gb": 2.0,
    },
]

AUDIT_EVENTS_EXAMPLE: dict[str, Any] = {
    "items": [
        {
            "id": "ae_000482",
            "at": "2026-12-18T11:42:00+05:30",
            "actor": {"id": "u_1a2b3c", "name": "Asha", "initials": "AK", "kind": "user"},
            "action": "model_promoted",
            "resource_type": "model",
            "resource_id": "retina-classifier",
            "resource_label": "retina-classifier v3",
            "summary": "retina-classifier v3 → production",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": "10.0.4.21",
            "client": "web",
            "outcome": "success",
        },
        {
            "id": "ae_000481",
            "at": "2026-12-18T11:40:00+05:30",
            "actor": {"id": "u_1a2b3c", "name": "Asha", "initials": "AK", "kind": "user"},
            "action": "deployment_created",
            "resource_type": "deployment",
            "resource_id": "dep-7f3a",
            "resource_label": "dep-7f3a",
            "summary": "dep-7f3a · Docker · 2 replicas",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": "10.0.4.21",
            "client": "web",
            "outcome": "success",
        },
        {
            "id": "ae_000480",
            "at": "2026-12-18T10:05:00+05:30",
            "actor": {"id": "u_chethan04", "name": "Chethan", "initials": "CH", "kind": "user"},
            "action": "secret_rotated",
            "resource_type": "secret",
            "resource_id": "S3_SECRET_ACCESS_KEY",
            "resource_label": "S3_SECRET_ACCESS_KEY",
            "summary": "S3_SECRET_ACCESS_KEY",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": "10.0.4.17",
            "client": "web",
            "outcome": "success",
        },
        {
            "id": "ae_000479",
            "at": "2026-12-18T09:31:00+05:30",
            "actor": {"id": "u_chethan04", "name": "Chethan", "initials": "CH", "kind": "user"},
            "action": "role_changed",
            "resource_type": "user",
            "resource_id": "u_ravi03",
            "resource_label": "Ravi",
            "summary": "Ravi: Viewer → Editor",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": "10.0.4.17",
            "client": "web",
            "outcome": "success",
        },
        {
            "id": "ae_000478",
            "at": "2026-12-18T08:03:00+05:30",
            "actor": {"id": "u_system02", "name": "System", "initials": "SY", "kind": "system"},
            "action": "run_stopped",
            "resource_type": "run",
            "resource_id": "c1d2e3f4-0000-4000-8000-000000000010",
            "resource_label": "run #10",
            "summary": "run #10 · out of GPU memory",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": None,
            "client": "worker lab-server-2",
            "outcome": "success",
        },
        {
            "id": "ae_000477",
            "at": "2026-12-17T18:20:00+05:30",
            "actor": {"id": "u_ravi03", "name": "Ravi", "initials": "RV", "kind": "user"},
            "action": "bundle_exported",
            "resource_type": "bundle",
            "resource_id": "bx_5e21c0",
            "resource_label": "vision-experiments.mwbundle",
            "summary": "vision-experiments.mwbundle (1.2 GB)",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": "10.0.4.33",
            "client": "CLI 0.4.1",
            "outcome": "success",
        },
        {
            "id": "ae_000476",
            "at": "2026-12-17T16:02:00+05:30",
            "actor": {"id": "u_chethan04", "name": "Chethan", "initials": "CH", "kind": "user"},
            "action": "token_created",
            "resource_type": "token",
            "resource_id": "t_ci",
            "resource_label": "ci-pipeline",
            "summary": "ci-pipeline · scope runs:write",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": "10.0.4.17",
            "client": "web",
            "outcome": "success",
        },
        {
            "id": "ae_000475",
            "at": "2026-12-17T14:47:00+05:30",
            "actor": {"id": "u_ravi03", "name": "Ravi", "initials": "RV", "kind": "user"},
            "action": "dataset_deleted",
            "resource_type": "dataset",
            "resource_id": "fundus-2024-draft",
            "resource_label": "fundus-2024-draft",
            "summary": "dataset fundus-2024-draft",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": "10.0.4.33",
            "client": "SDK 0.4.1",
            "outcome": "success",
        },
        {
            "id": "ae_000474",
            "at": "2026-12-14T17:11:00+05:30",
            "actor": {"id": "u_1a2b3c", "name": "Asha", "initials": "AK", "kind": "user"},
            "action": "deployment_created",
            "resource_type": "deployment",
            "resource_id": "dep-61c0",
            "resource_label": "dep-61c0",
            "summary": "dep-61c0 · retina-small v2",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": "10.0.4.21",
            "client": "web",
            "outcome": "success",
        },
        {
            "id": "ae_000473",
            "at": "2026-12-14T12:30:00+05:30",
            "actor": {"id": "u_chethan04", "name": "Chethan", "initials": "CH", "kind": "user"},
            "action": "role_changed",
            "resource_type": "user",
            "resource_id": "u_1a2b3c",
            "resource_label": "Asha",
            "summary": "Asha: Editor → Owner",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": "10.0.4.17",
            "client": "web",
            "outcome": "success",
        },
        {
            "id": "ae_000472",
            "at": "2026-12-14T09:02:00+05:30",
            "actor": {"id": "u_ravi03", "name": "Ravi", "initials": "RV", "kind": "user"},
            "action": "resource_deleted",
            "resource_type": "run",
            "resource_id": "c1d2e3f4-0000-4000-8000-000000000006",
            "resource_label": "run #6 artifacts",
            "summary": "run #6 artifacts (3.4 GB)",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": "10.0.4.33",
            "client": "web",
            "outcome": "success",
        },
        {
            "id": "ae_000471",
            "at": "2026-12-13T22:15:00+05:30",
            "actor": {"id": "u_system02", "name": "System", "initials": "SY", "kind": "system"},
            "action": "secret_rotated",
            "resource_type": "secret",
            "resource_id": "HF_TOKEN",
            "resource_label": "HF_TOKEN",
            "summary": "HF_TOKEN · scheduled rotation",
            "project_id": "p_1a2b3c4d5e6f",
            "ip": None,
            "client": "api",
            "outcome": "success",
        },
    ],
    "next_cursor": "eyJhdCI6IjIwMjYtMTItMTNUMjI6MTU6MDBaIn0",
    "total": 48,
}

planned(
    router,
    "GET",
    "/compute/backends",
    screen="Compute",
    summary="Executors the platform knows, which one is active and which are planned (header line and 'Ray cluster backend · coming soon').",
    response=list[ComputeBackend],
    example=[
        {
            "id": "local",
            "label": "Local executor",
            "description": "Steps run on a worker pool in the API process.",
            "state": "active",
        },
        {
            "id": "shared_memory",
            "label": "Shared workers",
            "description": "Several machines take steps from one Redis queue.",
            "state": "available",
        },
        ComputeBackend.EXAMPLE,
    ],
)
planned(
    router,
    "GET",
    "/compute/machines",
    screen="Compute",
    summary="Machines that can run steps, with hardware, heartbeat state and current utilisation.",
    response=list[Machine],
    example=COMPUTE_MACHINES_EXAMPLE,
)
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
    "/compute/utilization",
    screen="Compute",
    summary="Per-machine utilisation time series for the chart.",
    response=list[MachineUtilizationSeries],
    example=COMPUTE_UTILIZATION_EXAMPLE,
    query={
        "metric": "Literal['gpu','cpu','memory','vram'] - default gpu",
        "hours": "int - window, default 24, max 168",
    },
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
    "/compute/queue",
    screen="Compute",
    summary="Steps that are running or waiting, across all projects, with the memory each one reserves.",
    response=list[QueueEntry],
    example=COMPUTE_QUEUE_EXAMPLE,
)
planned(
    router,
    "GET",
    "/auth/invites",
    screen="Team",
    summary="Pending invites.",
    response=list[Invite],
    example=[
        Invite.EXAMPLE,
        {
            **Invite.EXAMPLE,
            "id": "inv_8a1f03",
            "email": "course-ta@uni.example",
            "role": "viewer",
            "sent_at": "2026-12-18T09:00:00Z",
            "expires_at": "2027-01-01T09:00:00Z",
        },
    ],
)
planned(
    router,
    "POST",
    "/auth/invites",
    screen="Team",
    summary="'Invite…': invite an email address with a role.",
    response=Invite,
    request=InviteRequest,
    status_code=201,
)
planned(
    router,
    "POST",
    "/auth/invites/{invite_id}/resend",
    screen="Team",
    summary="Resend an invite (new token, new sent_at).",
    response=Invite,
)
planned(
    router,
    "DELETE",
    "/auth/invites/{invite_id}",
    screen="Team",
    summary="Cancel an invite.",
    status_code=204,
)
planned(
    router,
    "GET",
    "/secrets",
    screen="Secrets",
    summary="Secrets of the project in X-Project-Id, metadata only (never values).",
    response=list[Secret],
    example=[
        {
            **Secret.EXAMPLE,
            "name": "HF_TOKEN",
            "stages": ["data_collection", "finetuning"],
            "created_at": "2026-11-12T09:00:00Z",
            "rotated_at": "2026-11-12T09:00:00Z",
            "rotation_policy_days": None,
            "rotation_due_at": None,
            "rotation_state": "no_policy",
        },
        {
            **Secret.EXAMPLE,
            "name": "S3_ACCESS_KEY_ID",
            "rotation_policy_days": None,
            "rotation_due_at": None,
            "rotation_state": "no_policy",
        },
        Secret.EXAMPLE,
        {
            **Secret.EXAMPLE,
            "name": "WANDB_API_KEY",
            "scope": "run",
            "execution_id": "c1d2e3f4-0000-4000-8000-000000000012",
            "scope_label": "Run #12 only",
            "stages": ["training"],
            "created_by": {"id": "u_1a2b3c", "name": "Asha K.", "kind": "user"},
            "created_at": "2026-12-14T09:00:00Z",
            "rotated_at": "2026-12-14T09:00:00Z",
            "rotation_policy_days": None,
            "rotation_due_at": None,
            "rotation_state": "no_policy",
        },
    ],
)
planned(
    router,
    "POST",
    "/secrets",
    screen="Secrets",
    summary="'Add secret': name, value, scope, stages.",
    response=Secret,
    request=SecretCreate,
    status_code=201,
)
planned(
    router,
    "PATCH",
    "/secrets/{name}",
    screen="Secrets",
    summary="'Edit': change scope or allowed stages (not the value).",
    response=Secret,
    request=SecretUpdate,
)
planned(
    router,
    "POST",
    "/secrets/{name}/rotate",
    screen="Secrets",
    summary="'Rotate…': replace the value and reset the rotation clock.",
    response=Secret,
    request=SecretRotate,
)
planned(
    router,
    "DELETE",
    "/secrets/{name}",
    screen="Secrets",
    summary="Delete a secret (from the Edit dialog).",
    status_code=204,
)
planned(
    router,
    "GET",
    "/secrets/usage",
    screen="Secrets",
    summary="'Recent use': reads by runs and denied attempts, newest first.",
    response=Page[SecretUseEvent],
    example={
        "items": [
            {
                "id": "su_04",
                "name": "HF_TOKEN",
                "outcome": "read",
                "execution_id": "c1d2e3f4-0000-4000-8000-000000000012",
                "stage": "finetuning",
                "description": "Read by run #12 · fine-tuning",
                "at": "2026-12-18T08:42:00+05:30",
            },
            {
                "id": "su_03",
                "name": "S3_ACCESS_KEY_ID",
                "outcome": "read",
                "execution_id": None,
                "stage": None,
                "description": "Read by artifact upload",
                "at": "2026-12-18T08:42:00+05:30",
            },
            {
                "id": "su_02",
                "name": "WANDB_API_KEY",
                "outcome": "read",
                "execution_id": "c1d2e3f4-0000-4000-8000-000000000012",
                "stage": "training",
                "description": "Read by run #12 · training",
                "at": "2026-12-18T08:42:00+05:30",
            },
            SecretUseEvent.EXAMPLE,
        ],
        "next_cursor": None,
    },
    query={
        "limit": "int - default 20, max 200",
        "cursor": "str - from next_cursor",
        "name": "str - optional, only this secret",
    },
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
    "GET",
    "/audit/facets",
    screen="AuditLog",
    summary="What the filters offer and the retention period: action types, resource types and their labels.",
    response=AuditFacets,
)
planned(
    router,
    "GET",
    "/audit/events",
    screen="AuditLog",
    summary="Audit events, newest first, filtered.",
    response=AuditEventPage,
    example=AUDIT_EVENTS_EXAMPLE,
    query={
        "limit": "int - default 12, max 200",
        "cursor": "str - from next_cursor",
        "actor_id": "str - optional",
        "action": "str - optional AuditAction value",
        "resource_type": "str - optional",
        "since": "datetime - optional, inclusive",
        "until": "datetime - optional, exclusive",
        "project_id": "str - optional; default all projects",
    },
)
planned(
    router,
    "GET",
    "/audit/events/{event_id}",
    screen="AuditLog",
    summary="'Details' of one event: request id and the before/after change.",
    response=AuditEventDetail,
)
planned(
    router,
    "GET",
    "/audit/events/export",
    screen="AuditLog",
    summary="'Export CSV' of every event that matches the same filters (no paging).",
    query={
        "actor_id": "str",
        "action": "str",
        "resource_type": "str",
        "since": "datetime",
        "until": "datetime",
        "project_id": "str",
    },
)
planned(
    router,
    "GET",
    "/sdk",
    screen="ApiSdk",
    summary="Connection details and code snippets for the project in X-Project-Id, per client (Python SDK, CLI, REST).",
    response=SdkInfo,
)
planned(
    router,
    "GET",
    "/bundles/export-preview",
    screen="Bundle",
    summary="What an export of the current project would contain: groups, items, sizes, per-item options and the default file name.",
    response=BundleExportPreview,
)
planned(
    router,
    "POST",
    "/bundles/exports",
    screen="Bundle",
    summary="'Export…': build the bundle with the chosen items and options.",
    response=BundleExportAccepted,
    request=BundleExportRequest,
    status_code=202,
)
planned(
    router,
    "GET",
    "/bundles/exports/{export_id}",
    screen="Bundle",
    summary="An export's state and, once ready, its file details.",
    response=BundleExport,
)
planned(
    router,
    "GET",
    "/bundles/exports/{export_id}/download",
    screen="Bundle",
    summary="Download the .mwbundle file.",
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
