"""Request and response models of the code sync (d21 "CodeView", d12 §6, ISS-0125)."""

from __future__ import annotations

from typing import Any, ClassVar

from pydantic import Field

from backend.api.schemas.base import Contract
from backend.api.schemas.model_studio import GraphChange


class CustomCodeRegion(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "node_id": "ordinal_head",
        "name": "OrdinalHead",
        "reason": "data-dependent loop cannot be shown as graph nodes",
        "inputs": ["x"],
        "outputs": ["logits"],
        "file": "custom/model_1.py",
        "start_line": 31,
        "end_line": 36,
    }
    node_id: str
    name: str
    reason: str = Field(description="why it is not representable")
    inputs: list[str]
    outputs: list[str]
    file: str
    start_line: int
    end_line: int


class CodeSyncRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "package": {"name": "retina-resnet18", "definitions": {}, "submodels": {}},
        "definition": None,
        "files": {"model.py": "..."},
        "base_content_hash": "sha256:4b0d...",
    }
    package: dict[str, Any] = Field(description="current working copy (existing schema: ModelPackage)")
    definition: str | None = Field(None, description="definition the code belongs to; default the main model")
    files: dict[str, str] = Field(description="edited sources")
    base_content_hash: str = Field(description="content_hash the edit started from")


class CodeSyncResult(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "in_sync": False,
        "package": {},
        "changes": [
            {
                "kind": "added",
                "node_uid": "ordinal_head",
                "node_id": "ordinal_head",
                "label": "Custom: OrdinalHead",
                "setting": None,
                "before": None,
                "after": "custom code",
            }
        ],
        "custom_nodes": [
            {
                "node_id": "ordinal_head",
                "name": "OrdinalHead",
                "reason": "data-dependent loop cannot be shown as graph nodes",
                "inputs": ["x"],
                "outputs": ["logits"],
                "file": "custom/model_1.py",
                "start_line": 31,
                "end_line": 36,
            }
        ],
        "report": {
            "valid": True,
            "content_hash": "sha256:9c1e...",
            "definition": "Model",
            "diagnostics": [],
            "counts": {"errors": 0, "warnings": 1},
            "nodes": {},
            "edges": [],
            "inputs": {"image": "float32 [B, 3, 224, 224]"},
            "outputs": {"logits": "float32 [B, 5]"},
            "symbols": {"B": 64},
            "summary": {
                "parameters": 1840000,
                "weights_bytes": 7360000,
                "activation_bytes": 43000000,
                "training_bytes_estimate": 3330000000,
                "batch_example": 64,
                "note": "Estimate: ...",
            },
        },
    }
    in_sync: bool = Field(description="the code maps to the graph with no changes")
    package: dict[str, Any] = Field(
        description="working copy with the changes applied (not saved) (existing schema: ModelPackage)"
    )
    changes: list[GraphChange] = Field(description="see GraphDiff")
    custom_nodes: list[CustomCodeRegion]
    report: dict[str, Any] = Field(
        description="validator report of the new graph, as POST /model-studio/validate returns it (ISS-0183: not yet "
        "the ValidationReport shape)"
    )


CustomCodeRegion.model_rebuild()
CodeSyncRequest.model_rebuild()
CodeSyncResult.model_rebuild()
