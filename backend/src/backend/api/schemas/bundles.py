"""Request and response models of the bundles routes (contracts from docs/design/d21)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from pydantic import Field

from backend.api.schemas.base import Contract
from backend.api.schemas.common import UserRef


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


class BundleImportApply(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "resolutions": {"model_graph:vit-retina": "rename"},
        "rename_to": {"model_graph:vit-retina": "vit-retina-imported"},
    }
    resolutions: dict[str, Literal["keep", "replace", "rename"]] = Field(
        description="by item key; items not listed use default_resolution"
    )
    rename_to: dict[str, str] | None = Field(None, description="optional new names for 'rename'")

