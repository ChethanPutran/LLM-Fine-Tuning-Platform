"""Planned contracts: studio screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import Contract, planned
from backend.api.planned.common import UserRef

router = APIRouter()


_TAIL_FROM = 5.0  # activations above this get the small tail of the example histogram


# Example data of the tensor inspector (the design's ViT run): one batch of 8 fundus images through retina-vit-tiny.
def _example_histogram(mean: float, std: float) -> dict[str, Any]:
    """28 bins from -6 to 8 of a roughly normal activation with a small tail above 5."""
    edges = [-6.0 + 0.5 * i for i in range(29)]
    weights = [
        math.exp(-((e + 0.25 - mean) ** 2) / (2 * std**2)) + (0.02 if e + 0.25 > _TAIL_FROM else 0.0)
        for e in edges[:-1]
    ]
    return {"bin_edges": edges, "counts": [max(1, round(w * 100000)) for w in weights]}


def _example_stats(shape: list[int], low: float, high: float, mean: float, std: float) -> dict[str, Any]:
    return {
        "shape": shape,
        "dtype": "float32",
        "device": "cpu",
        "min": low,
        "max": high,
        "mean": mean,
        "std": std,
        "nan_count": 0,
        "inf_count": 0,
        "histogram": _example_histogram(mean, std),
    }


def _example_attention(rows: int, cols: int) -> list[list[float]]:
    """CLS attention concentrated on two regions (the optic disc and a lesion) over a faint background."""
    return [
        [
            round(
                max(
                    math.exp(-((r - 5) ** 2 + (c - 3) ** 2) / 4),
                    0.85 * math.exp(-((r - 7) ** 2 + (c - 8) ** 2) / 3),
                    0.05 + ((r * 7 + c * 3) % 5) * 0.03,
                ),
                3,
            )
            for c in range(cols)
        ]
        for r in range(rows)
    ]


_TOKENS = [8, 197, 768]
_EXAMPLE_INSPECTED_NODES: dict[str, dict[str, Any]] = {
    key: {
        "label": label,
        "detail": detail,
        "category": category,
        "position": position,
        "output": stats,
        "params": {},
        "has_attention": key == "block3.attn",
        "heads": 12 if key == "block3.attn" else None,
    }
    for key, label, detail, category, position, stats in [
        (
            "input",
            "Input",
            "image [8, 3, 224, 224]",
            "input",
            [20, 40],
            _example_stats([8, 3, 224, 224], -2.12, 2.64, 0.08, 0.97),
        ),
        (
            "patch_embed",
            "PatchEmbedding",
            "16 × 16 patches · 192 → 768",
            "module",
            [250, 40],
            _example_stats([8, 196, 768], -4.87, 5.12, 0.01, 0.88),
        ),
        (
            "cls_pos",
            "+ CLS + positions",
            "learned",
            "module",
            [480, 40],
            _example_stats(_TOKENS, -4.91, 5.30, 0.01, 0.90),
        ),
        (
            "block2",
            "block2",
            "TransformerEncoderBlock",
            "module",
            [480, 200],
            _example_stats(_TOKENS, -5.88, 7.04, 0.002, 1.02),
        ),
        (
            "block3.attn",
            "block3.attn",
            "MultiheadAttention · 12 heads",
            "module",
            [250, 200],
            _example_stats(_TOKENS, -6.41, 7.92, 0.003, 1.07),
        ),
        (
            "block3.mlp",
            "block3.mlp",
            "MLP 768 → 3072 → 768",
            "module",
            [20, 200],
            _example_stats(_TOKENS, -6.02, 7.37, 0.004, 1.04),
        ),
        (
            "head",
            "Head",
            "LayerNorm · Linear 768 → 5",
            "module",
            [20, 360],
            _example_stats([8, 5], -3.21, 4.48, 0.11, 1.62),
        ),
    ]
}


class AssistantContext(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "kind": "pipeline",
        "pipeline": {"name": "retina-grading", "nodes": [], "edges": []},
        "graph_id": None,
        "dataset_ids": ["ds_fundus2025"],
    }
    kind: Literal["pipeline", "model_graph"]
    pipeline: dict[str, Any] | None = Field(
        None, description="same shape as config.pipeline_json in POST /pipelines/execute"
    )
    graph_id: str | None = Field(None)
    dataset_ids: list[str] | None = Field(None, description="datasets attached as context")


class AssistantConversation(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "ac_91b2",
        "title": "retina-grading · new pipeline",
        "context_kind": "pipeline",
        "created_at": "2026-12-18T11:00:00Z",
        "updated_at": "2026-12-18T11:02:30Z",
        "messages": [],
    }
    id: str
    title: str
    context_kind: Literal["pipeline", "model_graph"]
    created_at: datetime
    updated_at: datetime
    messages: list[AssistantMessage]


class AssistantConversationInput(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "context": {
            "kind": "pipeline",
            "pipeline": {"name": "retina-grading", "nodes": [], "edges": []},
            "graph_id": None,
        }
    }
    context: AssistantContext


class AssistantDraftStep(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "finetune_1",
        "name": "Fine-tune ResNet-18",
        "type": "finetuning",
        "summary": "ImageNet weights · 20 ep",
        "role": "transform",
        "config": {"model_name": "resnet18", "num_epochs": 20},
        "depends_on": ["split_1"],
        "action": "add",
    }
    id: str
    name: str
    type_: str = Field(description="stage id from GET /pipelines/stages", alias="type")
    summary: str | None = Field(None, description="one line under the name on the canvas, from the config")
    role: Literal["source", "transform", "split", "output"] = Field(
        "transform", description="what the step does to the data; colours its card as in data pipelines"
    )
    config: dict[str, Any] = Field(description="stage config, validated against the stage config model")
    depends_on: list[str]
    action: Literal["add", "update", "remove"]


class AssistantEvidence(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "kind": "dataset",
        "label": "fundus-2025 has 5 classes, imbalanced (Proliferative 3%)",
        "dataset_id": "ds_fundus2025",
        "files": None,
    }
    kind: Literal["dataset", "file_list", "validation", "stage_catalog"]
    label: str
    dataset_id: str | None = Field(None)
    files: list[str] | None = Field(None, description="for 'Show Files' (capped, e.g. 200)")


class AssistantMessage(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "am_3",
        "role": "assistant",
        "text": "The model expects 3-channel images, but 212 files in the dataset are greyscale (1 channel). Converting them to RGB in the Resize step fixes it.",
        "created_at": "2026-12-18T11:02:30Z",
        "proposals": [
            {
                "id": "ap_2",
                "kind": "fix",
                "title": "Convert greyscale images to RGB",
                "status": "pending",
                "steps": [
                    {
                        "id": "resize_1",
                        "name": "Resize + augment",
                        "type": "preprocessing",
                        "config": {"to_rgb": True},
                        "depends_on": ["clean_1"],
                        "action": "update",
                    }
                ],
                "problems": [],
            }
        ],
        "based_on": [
            {
                "kind": "file_list",
                "label": "212 greyscale files in fundus-2025",
                "dataset_id": "ds_fundus2025",
                "files": ["grade0/img_0012.png"],
            }
        ],
        "suggestions": ["Show the class balance", "Use a ViT instead"],
    }
    id: str
    role: Literal["user", "assistant"]
    text: str
    created_at: datetime
    proposals: list[AssistantProposal]
    based_on: list[AssistantEvidence] = Field(description="'Based on: …'")
    suggestions: list[str] = Field(description="follow-up chips")


class AssistantMessageInput(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "text": "Why is the Fine-tune step red?",
        "context": {
            "kind": "pipeline",
            "pipeline": {"nodes": [], "edges": []},
            "graph_id": None,
            "dataset_ids": ["ds_fundus2025"],
        },
        "focus_step": "finetune_1",
    }
    text: str = Field(description="1..8000 chars")
    context: AssistantContext = Field(description="canvas state now")
    focus_step: str | None = Field(None, description="step id the question is about (e.g. clicking a red step)")


class AssistantProposal(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "ap_1",
        "kind": "draft_pipeline",
        "title": "Retina grading pipeline",
        "status": "pending",
        "steps": [
            {
                "id": "split_1",
                "name": "Split",
                "type": "preprocessing",
                "config": {"split": "stratified", "ratios": [0.8, 0.1, 0.1]},
                "depends_on": ["resize_1"],
                "action": "add",
            }
        ],
        "problems": [
            {
                "step_id": "finetune_1",
                "message": "212 greyscale files; the model expects 3 channels",
                "severity": "error",
            }
        ],
        "rationale": "ResNet-18 because 8k images is small for a ViT; stratified split because the classes are uneven.",
    }
    id: str
    kind: Literal["draft_pipeline", "add_steps", "update_steps", "fix"]
    title: str
    status: Literal["pending", "applied", "partially_applied", "discarded"]
    steps: list[AssistantDraftStep]
    applied_step_ids: list[str] = Field(
        default_factory=list, description="steps the user accepted one by one (the rest are still drafts)"
    )
    problems: list[dict[str, Any]] = Field(
        description="{step_id, message, severity: Literal['error','warning']} ('Draft · 1 problem')"
    )
    rationale: str | None = Field(None, description="'I picked ResNet-18 because…'")


class AssistantProposalPatch(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"status": "partially_applied", "applied_step_ids": ["clean_1", "resize_1"]}
    status: Literal["applied", "partially_applied", "discarded"]
    applied_step_ids: list[str] | None = Field(None)


class AttentionMap(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "node": "block3_attn",
        "head": 3,
        "sample": 2,
        "query": "cls",
        "source_grid": [14, 14],
        "grid": [12, 12],
        "values": _example_attention(12, 12),
        "note": "Attention concentrates on the optic disc and the lesion area.",
    }
    node: str
    head: int
    sample: int
    query: Literal["cls", "mean"]
    source_grid: list[int] = Field(description="patch grid, e.g. [14, 14]")
    grid: list[int] = Field(description="displayed grid after pooling")
    values: list[list[float]] = Field(description="normalised 0..1, rows x cols of grid")
    note: str | None = Field(None, description="NEW, one sentence on where the attention concentrates")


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
    report: ValidationReport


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


class CustomComponentInput(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "name": "GatedSpatialAttention",
        "category": "attention",
        "ports": [
            {"direction": "in", "name": "x", "shape": "[B, C, H, W]"},
            {"direction": "out", "name": "y", "shape": "[B, C, H, W]"},
        ],
        "params": [
            {"name": "kernel_size", "type": "int", "default": 7},
            {"name": "gate", "type": "bool", "default": True},
        ],
        "init_source": "self.conv = nn.Conv2d(2, 1, kernel_size, padding=kernel_size // 2)",
        "forward_source": "def forward(self, x):\n    a = x.mean(1, keepdim=True)\n    m = x.amax(1, keepdim=True)\n    w = self.conv(torch.cat([a, m], 1))\n    return x * torch.sigmoid(w)",
        "shape_rule": "out = x",
    }
    name: str = Field(description="class name, e.g. GatedSpatialAttention")
    category: str = Field(description="catalog category id")
    ports: list[CustomPort]
    params: list[CustomParam]
    init_source: str = Field(description="body of __init__ (layers it owns)")
    forward_source: str = Field(description="def forward(...) source")
    shape_rule: str = Field(description="output shape expression, e.g. 'out = x'")


class CustomComponent(CustomComponentInput):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "cc_51e0a9d2c4b7",
        "status": "draft",
        "ref": None,
        "source_hash": "sha256:77ab...",
        "last_test": {
            "ok": True,
            "source_hash": "sha256:77ab...",
            "input_shapes": {"x": [2, 256, 14, 14]},
            "output_shapes": {"y": [2, 256, 14, 14]},
            "expected_shapes": {"y": [2, 256, 14, 14]},
            "parameters": 98,
            "matches_rule": True,
            "error": None,
            "seconds": 0.31,
            "tested_at": "2026-12-18T09:21:04Z",
        },
        "created_at": "2026-12-18T09:00:00Z",
        "updated_at": "2026-12-18T09:20:00Z",
        "name": "GatedSpatialAttention",
        "category": "attention",
        "ports": CustomComponentInput.EXAMPLE["ports"],
        "params": CustomComponentInput.EXAMPLE["params"],
        "init_source": CustomComponentInput.EXAMPLE["init_source"],
        "forward_source": CustomComponentInput.EXAMPLE["forward_source"],
        "shape_rule": "out = x",
    }
    id: str = Field(description="cc_<12 hex>")
    status: Literal["draft", "registered"]
    ref: str | None = Field(None, description="catalog ref once registered, e.g. custom.GatedSpatialAttention@1")
    source_hash: str = Field(description="sha256 of ports, params, sources and shape rule")
    last_test: CustomComponentTestResult | None = Field(None)
    created_at: datetime
    updated_at: datetime


class CustomComponentTestRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"input_shapes": {"x": [2, 256, 14, 14]}, "params": None}
    input_shapes: dict[str, list[int]] | None = Field(
        None, description="concrete shapes per input port; default from the port symbols with B=2"
    )
    params: dict[str, Any] | None = Field(None, description="parameter values; default the declared defaults")


class CustomComponentTestResult(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "ok": True,
        "source_hash": "sha256:77ab...",
        "input_shapes": {"x": [2, 256, 14, 14]},
        "output_shapes": {"y": [2, 256, 14, 14]},
        "expected_shapes": {"y": [2, 256, 14, 14]},
        "parameters": 98,
        "matches_rule": True,
        "error": None,
        "seconds": 0.31,
        "tested_at": "2026-12-18T09:21:04Z",
    }
    ok: bool
    source_hash: str = Field(description="source the test ran on")
    input_shapes: dict[str, list[int]]
    output_shapes: dict[str, list[int]]
    expected_shapes: dict[str, list[int]] = Field(description="from the shape rule")
    parameters: int
    matches_rule: bool
    error: str | None = Field(None)
    seconds: float
    tested_at: datetime


class CustomParam(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"name": "kernel_size", "type": "int", "default": 7}
    name: str
    type_: Literal["int", "float", "bool", "str"] = Field(alias="type")
    default: int | float | bool | str | None = Field(None)


class CustomPort(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"direction": "in", "name": "x", "shape": "[B, C, H, W]"}
    direction: Literal["in", "out"]
    name: str = Field(description="identifier")
    shape: str = Field(description="symbolic shape, e.g. '[B, C, H, W]'")


class Diagnostic(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "code": "E-SHAPE-002",
        "message": "Linear in_features 512 does not match its input 768",
        "severity": "error",
        "node": "lin",
        "port": "x",
        "param": "in_features",
        "edge": 3,
        "detail": "CLS pool outputs 768 features per image, so this layer cannot accept it.",
        "expected": "float32 [B, 512]",
        "actual": "float32 [B, 768]",
        "fixes": [
            {
                "label": "Set in_features = 768",
                "safe": True,
                "op": {"type": "set_param", "node": "lin", "param": "in_features", "value": 768},
            }
        ],
    }
    code: str = Field(description="d09 §11.2 code, e.g. E-SHAPE-002")
    message: str = Field(description="one-line title")
    severity: Literal["error", "warning", "info"]
    node: str | None = Field(None)
    port: str | None = Field(None)
    param: str | None = Field(None)
    edge: int | None = Field(None, description="index into edges")
    fixes: list[DiagnosticFix] | None = Field(None)
    detail: str | None = Field(None, description="NEW, why it is a problem")
    expected: str | None = Field(None, description="NEW, expected type text, e.g. '[B, 512]'")
    actual: str | None = Field(None, description="NEW, actual type text, e.g. '[B, 768]'")


class DiagnosticFix(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "label": "Use bf16",
        "safe": False,
        "op": {"type": "set_target", "field": "precision", "value": "bf16"},
    }
    label: str = Field(description="button text")
    safe: bool = Field(description="NEW, included in 'Fix All Safe'")
    op: dict[str, Any] = Field(
        description="{type: Literal['set_param','insert_before','set_input_dtype','connect','set_target','set_symbol_example'], node?, param?, value?, port?, op?, params?, src?, dst?, field?, symbol?}"
    )


class DiffEdge(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"src": "block:out", "dst": "mean:x", "status": "removed"}
    src: str = Field(description="node:port")
    dst: str = Field(description="node:port")
    status: Literal["added", "removed", "unchanged"]


class DiffNode(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "uid": "mean",
        "id": "mean",
        "label": "Mean pool",
        "definition": "Model",
        "status": "removed",
    }
    uid: str
    id: str
    label: str
    detail: str | None = Field(None, description="NEW, one-line summary under the label, e.g. 'heads 12 · RMSNorm'")
    definition: str
    status: Literal["added", "removed", "changed", "unchanged"]
    position: list[float] | None = Field(None, description="NEW, [x, y] of the node in the Merged view")


class DiffSize(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "parameters_before": 85800000,
        "parameters_after": 86390000,
        "training_bytes_before": 10093173145,
        "training_bytes_after": 10844792422,
        "batch_example": 32,
        "nodes_before": 8,
        "nodes_after": 9,
    }
    parameters_before: int
    parameters_after: int
    training_bytes_before: int | None = Field(None)
    training_bytes_after: int | None = Field(None)
    batch_example: int | None = Field(None, description="batch both estimates use")
    nodes_before: int
    nodes_after: int


class DryRunResult(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "ok": True,
        "device": "meta",
        "outputs": {"logits": [64, 5]},
        "mismatches": [],
        "seconds": 0.041,
    }
    ok: bool
    device: Literal["meta", "cpu"] | None = Field(None)
    outputs: dict[str, list[int]] | None = Field(None)
    mismatches: list[dict[str, Any]] | None = Field(None, description="{output, static, actual}")
    error: str | None = Field(None)
    seconds: float


class GraphChange(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "kind": "changed",
        "node_uid": "head",
        "node_id": "head",
        "label": "Classifier head",
        "setting": "input",
        "before": "Mean pool",
        "after": "Dropout",
    }
    kind: Literal["added", "removed", "changed"]
    node_uid: str
    node_id: str
    label: str
    setting: str | None = Field(None, description="param name, 'input' for rewiring, null for whole-node add/remove")
    before: str | None = Field(None, description="display text")
    after: str | None = Field(None, description="display text")


_RAVI = {"id": "u_ravi", "name": "Ravi", "initials": "RV", "color": 2}
_CHETHAN = {"id": "u_chethan", "name": "Chethan", "initials": "CH", "color": 0}
_ASHA = {"id": "u_asha", "name": "Asha", "initials": "AK", "color": 1}


class GraphParticipant(UserRef):
    EXAMPLE: ClassVar[dict[str, Any]] = _RAVI
    initials: str | None = Field(None, description="NEW, avatar text, e.g. 'RV'")
    color: int | None = Field(None, description="NEW, presence colour slot of the person in this graph (0-based)")


class GraphComment(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "gc_7f1",
        "number": 2,
        "pin_color": 0,
        "node_uid": "head_7c2e",
        "node_label": "Classifier head",
        "author": _RAVI,
        "text": "Val loss climbs after epoch 9. Should we add dropout 0.1 before the head?",
        "mentions": [],
        "created_at": "2026-12-18T05:12:00Z",
        "resolved": False,
        "resolved_by": None,
        "resolved_at": None,
        "replies": [
            {
                "id": "cr_02",
                "author": _CHETHAN,
                "text": "@Ravi agreed. Sweep 12 had dropout and it scored +0.8 points.",
                "mentions": ["u_ravi"],
                "created_at": "2026-12-18T05:18:00Z",
            },
            {
                "id": "cr_03",
                "author": _ASHA,
                "text": "Adding it now. I will leave this open until the next run finishes.",
                "mentions": [],
                "created_at": "2026-12-18T05:21:00Z",
            },
        ],
    }
    id: str
    number: int | None = Field(None, description="NEW, 1-based thread number in the graph, shown on the node's pin")
    pin_color: int | None = Field(None, description="NEW, colour slot of the pin (presence palette, 0-based)")
    node_uid: str
    node_label: str = Field(description="label at the time of reading, e.g. 'Classifier head'")
    author: GraphParticipant
    text: str
    mentions: list[str]
    created_at: datetime
    resolved: bool
    resolved_by: UserRef | None = Field(None)
    resolved_at: datetime | None = Field(None)
    replies: list[GraphCommentReply]


class LiveCursor(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"x": 640, "y": 150}
    x: float = Field(description="canvas x of the pointer in the edited definition's layout coordinates")
    y: float = Field(description="canvas y of the pointer")


class LiveParticipant(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "user": _ASHA,
        "you": False,
        "node_uid": "block_e410",
        "editing": True,
        "cursor": LiveCursor.EXAMPLE,
    }
    user: GraphParticipant
    you: bool = Field(description="this connection's own entry (no cursor or tag is drawn for it)")
    node_uid: str | None = Field(None, description="uid of the node the person has selected, if any")
    editing: bool = Field(False, description="the person is changing a setting of that node right now")
    cursor: LiveCursor | None = Field(None, description="last pointer position on the canvas; null when off the canvas")


class LiveChange(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "author": _ASHA,
        "node_uid": "block_e410",
        "node_label": "Encoder block",
        "setting": "heads",
        "before": "8",
        "after": "12",
        "at": "2026-12-18T05:22:00Z",
    }
    author: GraphParticipant
    node_uid: str
    node_label: str = Field(description="node label at the time of the change")
    setting: str | None = Field(None, description="param name; null for an added, removed or rewired node")
    before: str | None = Field(None, description="display text")
    after: str | None = Field(None, description="display text")
    at: datetime


class LiveRoom(Contract):
    """The live editing room's state: the snapshot the socket sends first, then keeps current with presence and
    change events. The studio draws the avatars, the "Live · N editing" status, co-editors' cursors and node tags, and
    a toast for the latest change by someone else."""

    EXAMPLE: ClassVar[dict[str, Any]] = {
        "graph_id": "mg_2c44c63c91e7",
        "revision_number": 42,
        "synced": True,
        "validated_by_server": True,
        "participants": [
            {"user": _CHETHAN, "you": True, "node_uid": None, "editing": False, "cursor": None},
            LiveParticipant.EXAMPLE,
            {
                "user": _RAVI,
                "you": False,
                "node_uid": "head_7c2e",
                "editing": False,
                "cursor": {"x": 790, "y": 300},
            },
        ],
        "recent_changes": [LiveChange.EXAMPLE],
    }
    graph_id: str
    revision_number: int = Field(description="revision the room's working copy is based on")
    synced: bool = Field(description="every local change has been accepted by the server")
    validated_by_server: bool = Field(description="the working copy was validated by the server after the last change")
    participants: list[LiveParticipant] = Field(description="everyone in the room, this connection included")
    recent_changes: list[LiveChange] = Field(description="the latest changes by others, newest first")


class GraphCommentList(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "threads": [
            GraphComment.EXAMPLE,
            {
                **GraphComment.EXAMPLE,
                "id": "gc_3a9",
                "number": 1,
                "pin_color": 1,
                "node_uid": "patch_91b0",
                "node_label": "Patch embed",
                "author": _ASHA,
                "text": "Try 14×14 patches for small lesions?",
                "created_at": "2026-12-17T09:30:00Z",
                "replies": [
                    {
                        "id": "cr_04",
                        "author": _CHETHAN,
                        "text": "Worth a sweep.",
                        "mentions": [],
                        "created_at": "2026-12-17T10:02:00Z",
                    },
                    {
                        "id": "cr_05",
                        "author": _RAVI,
                        "text": "Agreed.",
                        "mentions": [],
                        "created_at": "2026-12-17T10:40:00Z",
                    },
                ],
            },
            {
                **GraphComment.EXAMPLE,
                "id": "gc_c41",
                "number": 3,
                "pin_color": 2,
                "node_uid": "loss_5d17",
                "node_label": "Cross-entropy",
                "author": _CHETHAN,
                "text": "Weight classes by frequency, Proliferative is rare.",
                "created_at": "2026-12-16T11:05:00Z",
                "replies": [],
            },
        ],
        "open_count": 3,
        "resolved_count": 4,
    }
    threads: list[GraphComment] = Field(description="matching the status filter, latest activity first")
    open_count: int = Field(description="NEW, open threads in the graph")
    resolved_count: int = Field(description="NEW, resolved threads in the graph ('Show resolved (4)')")


class GraphCommentInput(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "node_uid": "head_7c2e",
        "text": "Val loss climbs after epoch 9. Should we add dropout 0.1 before the head?",
    }
    node_uid: str
    text: str = Field(description="1..4000 chars")


class GraphCommentPatch(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"resolved": True}
    resolved: bool


class GraphCommentReply(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "cr_02",
        "author": _CHETHAN,
        "text": "@Ravi agreed. Sweep 12 had dropout and it scored +0.8 points.",
        "mentions": ["u_ravi"],
        "created_at": "2026-12-18T05:18:00Z",
    }
    id: str
    author: GraphParticipant
    text: str
    mentions: list[str] = Field(description="user ids")
    created_at: datetime


class GraphDiff(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "base": {
            "hash": "sha256:0be2...",
            "number": 38,
            "created_at": "2026-12-09T11:00:00Z",
            "parent": None,
            "author": {"id": "u_asha", "name": "Asha"},
        },
        "head": {
            "hash": "sha256:a41f...",
            "number": 42,
            "created_at": "2026-12-14T16:20:00Z",
            "parent": "sha256:9d0c...",
            "author": {"id": "u_chethan", "name": "Chethan"},
        },
        "nodes": [
            {
                "uid": uid,
                "id": uid,
                "label": label,
                "detail": detail,
                "definition": "Model",
                "status": status,
                "position": [x, y],
            }
            for uid, label, detail, status, x, y in [
                ("in", "Image input", "uint8 [B,3,224,224]", "unchanged", 20, 50),
                ("patch", "Patch embed", "conv 16×16 → 768", "unchanged", 200, 50),
                ("rope", "Rotary embeddings", "dim 64 · base 10000", "added", 380, 50),
                ("block", "Encoder × 12", "heads 12 · RMSNorm", "changed", 560, 50),
                ("pool", "CLS pool", "token 0", "unchanged", 740, 50),
                ("drop", "Dropout", "p 0.1", "added", 920, 50),
                ("mean", "Mean pool", "over tokens", "removed", 740, 200),
                ("head", "Classifier head", "768 → 5", "changed", 920, 200),
                ("loss", "Cross-entropy", "label smoothing 0.1", "unchanged", 560, 200),
            ]
        ],
        "edges": [
            {"src": "in:out", "dst": "patch:x", "status": "unchanged"},
            {"src": "patch:out", "dst": "rope:x", "status": "added"},
            {"src": "rope:out", "dst": "block:x", "status": "added"},
            {"src": "block:out", "dst": "pool:x", "status": "unchanged"},
            {"src": "pool:out", "dst": "drop:x", "status": "added"},
            {"src": "drop:out", "dst": "head:x", "status": "added"},
            {"src": "block:out", "dst": "mean:x", "status": "removed"},
            {"src": "mean:out", "dst": "head:x", "status": "removed"},
            {"src": "head:out", "dst": "loss:logits", "status": "unchanged"},
        ],
        "changes": [
            {
                "kind": kind,
                "node_uid": uid,
                "node_id": uid,
                "label": label,
                "setting": setting,
                "before": before,
                "after": after,
            }
            for kind, uid, label, setting, before, after in [
                ("added", "rope", "Rotary embeddings", None, None, "dim 64, base 10000"),
                ("added", "drop", "Dropout", None, None, "p 0.1 before head"),
                ("removed", "mean", "Mean pool", None, "mean over tokens", "— (CLS pool used)"),
                ("changed", "block", "Encoder × 12", "heads", "8", "12"),
                ("changed", "block", "Encoder × 12", "norm", "LayerNorm", "RMSNorm"),
                ("changed", "block", "Encoder × 12", "position", "learned absolute", "rotary"),
                ("changed", "head", "Classifier head", "input", "Mean pool", "Dropout"),
            ]
        ],
        "counts": {"added": 2, "removed": 1, "changed": 2, "unchanged": 4},
        "size": {
            "parameters_before": 85800000,
            "parameters_after": 86390000,
            "training_bytes_before": 10093173145,
            "training_bytes_after": 10844792422,
            "batch_example": 32,
            "nodes_before": 8,
            "nodes_after": 9,
        },
    }
    base: GraphRevision
    head: GraphRevision
    nodes: list[DiffNode] = Field(description="union of both revisions for the Merged view")
    edges: list[DiffEdge]
    changes: list[GraphChange] = Field(description="'Changed settings' table")
    counts: dict[str, int] = Field(description="added, removed, changed, unchanged")
    size: DiffSize


class GraphReplyInput(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"text": "@Ravi agreed. Sweep 12 had dropout and it scored +0.8 points."}
    text: str = Field(description="1..4000 chars")


class GraphRevision(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "hash": "sha256:a41f...",
        "number": 42,
        "created_at": "2026-12-14T16:20:00Z",
        "parent": "sha256:0be2...",
        "author": {"id": "u_chethan", "name": "Chethan"},
    }
    hash: str
    number: int = Field(description="NEW, 1-based ('rev 38')")
    created_at: datetime
    parent: str | None = Field(None)
    author: UserRef | None = Field(None, description="NEW")


class GraphRun(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "execution_id": "6f1d2c3a-0e1b-4c9d-9a51-2b8e7d4c1a90",
        "name": "Run #11",
        "revision": "sha256:a41f...",
        "status": "completed",
        "started_at": "2026-12-14T17:00:00Z",
        "dataset": "var/data/fundus-2025-clean",
        "recipe_hash": "sha256:3e9b...",
        "metrics": {"val_acc": 0.912},
    }
    execution_id: str
    name: str = Field(description="run display name, e.g. 'Run #11'")
    revision: str = Field(description="pinned revision hash")
    status: str = Field(description="execution status")
    started_at: datetime | None = Field(None)
    dataset: str | None = Field(None, description="training data input (path or dataset id)")
    recipe_hash: str | None = Field(None, description="sha256 of the training step settings")
    metrics: dict[str, float] = Field(description="e.g. {'accuracy': 0.912}")


class GraphTargetReport(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "backend": "torch",
        "device": "auto",
        "precision": "fp32",
        "memory_fraction": 0.9,
        "resolved_device": "cuda",
        "device_memory_bytes": 25769803776,
        "training_bytes_estimate": 3330000000,
    }
    backend: Literal["torch", "onnx", "torch_int8"]
    device: Literal["auto", "cpu", "cuda"]
    precision: Literal["fp32", "bf16", "fp16"]
    memory_fraction: float
    resolved_device: Literal["cpu", "cuda"]
    device_memory_bytes: int
    training_bytes_estimate: int | None = Field(None, description="scaled for precision")


class Inspection(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "id": "job_8f2c",
        "status": "completed",
        "revision": "sha256:12aa...",
        "revision_number": 3,
        "dataset_id": "ds_fundus2025clean",
        "dataset_name": "fundus-2025-clean",
        "split": "val",
        "batch_size": 8,
        "duration_ms": 212,
        "error": None,
        "created_at": "2026-12-18T10:02:11Z",
        "nodes": _EXAMPLE_INSPECTED_NODES,
        "edges": [
            {"src": src, "dst": dst, "shape": _EXAMPLE_INSPECTED_NODES[src]["output"]["shape"]}
            for src, dst in [
                ("input", "patch_embed"),
                ("patch_embed", "cls_pos"),
                ("cls_pos", "block2"),
                ("block2", "block3.attn"),
                ("block3.attn", "block3.mlp"),
                ("block3.mlp", "head"),
            ]
        ],
    }
    id: str
    status: Literal["queued", "running", "completed", "failed", "cancelled"]
    revision: str
    dataset_id: str
    split: str | None = Field(None)
    batch_size: int
    duration_ms: int | None = Field(None)
    error: str | None = Field(None)
    nodes: dict[str, NodeInspection] = Field(
        description="empty until completed; keyed by module path, e.g. 'block3.attn'"
    )
    edges: list[InspectionEdge] = Field(
        default_factory=list, description="NEW, data flow between the inspected modules with the measured shape"
    )
    revision_number: int | None = Field(None, description="NEW, 'rev 3'")
    dataset_name: str | None = Field(None, description="NEW, display name of the dataset")
    created_at: datetime


class InspectionRequest(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "revision": "sha256:12aa...",
        "dataset_id": "ds_fundus2025clean",
        "split": "val",
        "batch_size": 8,
        "checkpoint": None,
        "seed": 42,
    }
    revision: str | None = Field(None, description="revision hash; default the working copy")
    dataset_id: str
    split: str | None = Field(None, description="sub-folder or split name, e.g. 'val'")
    batch_size: int = Field(description="default 8, max from config")
    checkpoint: str | None = Field(None, description="model artifact path to load weights; None = initial weights")
    seed: int = Field(description="default 42")


class InspectionEdge(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {"src": "block2", "dst": "block3.attn", "shape": [8, 197, 768]}
    src: str = Field(description="module path")
    dst: str = Field(description="module path")
    shape: list[int] = Field(description="measured output shape of src")


class NodeInspection(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = _EXAMPLE_INSPECTED_NODES["block3.attn"]
    label: str | None = Field(None, description="NEW, display name, e.g. 'block3.attn'")
    detail: str | None = Field(None, description="NEW, one-line summary, e.g. 'MultiheadAttention · 12 heads'")
    category: Literal["input", "module", "output"] | None = Field(None, description="NEW, colour of the node")
    position: list[float] | None = Field(None, description="NEW, [x, y] in the inspector's graph view")
    output: TensorStats
    params: dict[str, TensorStats] = Field(description="parameter name -> stats (Params tab)")
    has_attention: bool
    heads: int | None = Field(None)


class TensorStats(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = _EXAMPLE_INSPECTED_NODES["block3.attn"]["output"]
    shape: list[int]
    dtype: str
    device: str
    min: float
    max: float
    mean: float
    std: float
    nan_count: int
    inf_count: int
    histogram: dict[str, Any] = Field(description="{bin_edges: list[float] (n+1), counts: list[int] (n)}")


class ValidationEdge(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "index": 3,
        "src": "conv1:out",
        "dst": "bn1:x",
        "type": "float32 [B, 32, 112, 112]",
    }
    index: int = Field(description="edge position in the definition")
    src: str = Field(description="node:port")
    dst: str = Field(description="node:port")
    type_: str | None = Field(None, description="tensor type text shown on the edge", alias="type")


class ValidationNode(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "component": "pkg.ResBlock",
        "label": "ResBlock",
        "params": 1520000,
        "outputs": {"out": "float32 [B, 256, 14, 14]"},
        "resolved_params": {"in_channels": 32, "out_channels": 256, "repeat": 4},
        "inputs": {"x": "float32 [B, 32, 112, 112]"},
        "activation_bytes": 41000000,
    }
    component: str = Field(description="component ref, e.g. core.nn.Conv2d@1")
    label: str
    params: int | None = Field(None, description="parameter count")
    outputs: dict[str, str] = Field(description="output port -> type text")
    resolved_params: dict[str, Any] | None = Field(None)
    definition: str | None = Field(None, description="set for nodes inside a subgraph instance")
    inputs: dict[str, str] = Field(description="NEW: input port -> type text")
    activation_bytes: int | None = Field(
        None, description="NEW: fp32 bytes of this node's outputs at the example symbol values"
    )


class ValidationReport(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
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
    }
    valid: bool = Field(description="no error diagnostics")
    content_hash: str
    definition: str = Field(description="definition analysed")
    diagnostics: list[Diagnostic]
    counts: dict[str, int] = Field(description="errors, warnings (info added by the Validation extension)")
    nodes: dict[str, ValidationNode]
    edges: list[ValidationEdge]
    inputs: dict[str, str] = Field(description="graph input port -> type text")
    outputs: dict[str, str] = Field(description="graph output port -> type text")
    symbols: dict[str, int] = Field(description="example values per symbol")
    summary: ValidationSummary
    target: GraphTargetReport | None = Field(None, description="only when the main definition is validated")
    dry_run: DryRunResult | None = Field(None, description="when dry_run=true and the graph is valid")


class ValidationSummary(Contract):
    EXAMPLE: ClassVar[dict[str, Any]] = {
        "parameters": 1840000,
        "weights_bytes": 7360000,
        "activation_bytes": 43000000,
        "training_bytes_estimate": 3330000000,
        "batch_example": 64,
        "note": "Estimate: ...",
    }
    parameters: int
    weights_bytes: int
    activation_bytes: int | None = Field(None)
    training_bytes_estimate: int | None = Field(None, description="fp32 weights+grads+AdamW+2x activations")
    batch_example: int | None = Field(None)
    note: str


AssistantContext.model_rebuild()
AssistantConversation.model_rebuild()
AssistantConversationInput.model_rebuild()
AssistantDraftStep.model_rebuild()
AssistantEvidence.model_rebuild()
AssistantMessage.model_rebuild()
AssistantMessageInput.model_rebuild()
AssistantProposal.model_rebuild()
AssistantProposalPatch.model_rebuild()
AttentionMap.model_rebuild()
CodeSyncRequest.model_rebuild()
CodeSyncResult.model_rebuild()
CustomCodeRegion.model_rebuild()
CustomComponentInput.model_rebuild()
CustomComponent.model_rebuild()
CustomComponentTestRequest.model_rebuild()
CustomComponentTestResult.model_rebuild()
CustomParam.model_rebuild()
CustomPort.model_rebuild()
Diagnostic.model_rebuild()
DiagnosticFix.model_rebuild()
DiffEdge.model_rebuild()
DiffNode.model_rebuild()
DiffSize.model_rebuild()
DryRunResult.model_rebuild()
GraphChange.model_rebuild()
GraphComment.model_rebuild()
GraphCommentList.model_rebuild()
GraphParticipant.model_rebuild()
GraphCommentInput.model_rebuild()
GraphCommentPatch.model_rebuild()
GraphCommentReply.model_rebuild()
GraphDiff.model_rebuild()
GraphReplyInput.model_rebuild()
GraphRevision.model_rebuild()
GraphRun.model_rebuild()
GraphTargetReport.model_rebuild()
Inspection.model_rebuild()
InspectionRequest.model_rebuild()
InspectionEdge.model_rebuild()
NodeInspection.model_rebuild()
TensorStats.model_rebuild()
ValidationEdge.model_rebuild()
ValidationNode.model_rebuild()
ValidationReport.model_rebuild()
ValidationSummary.model_rebuild()

planned(
    router,
    "POST",
    "/model-studio/code-sync",
    screen="CodeView",
    summary="Parse an edited model.py back into graph changes; unrepresentable regions become custom-code nodes",
    response=CodeSyncResult,
    request=CodeSyncRequest,
)
planned(
    router,
    "GET",
    "/model-studio/custom-components",
    screen="ComponentLibrary",
    summary="The project's custom components (drafts and registered)",
    response=list[CustomComponent],
)
planned(
    router,
    "POST",
    "/model-studio/custom-components",
    screen="ComponentLibrary",
    summary="Create a draft custom component",
    response=CustomComponent,
    request=CustomComponentInput,
    status_code=201,
)
planned(
    router,
    "PUT",
    "/model-studio/custom-components/{component_id}",
    screen="ComponentLibrary",
    summary="Update a draft (a registered component becomes a new draft version)",
    response=CustomComponent,
    request=CustomComponentInput,
)
planned(
    router,
    "DELETE",
    "/model-studio/custom-components/{component_id}",
    screen="ComponentLibrary",
    summary="Delete a draft or unregister a component",
    status_code=204,
)
planned(
    router,
    "POST",
    "/model-studio/custom-components/{component_id}/test",
    screen="ComponentLibrary",
    summary="'Run Test': build the module in the sandbox, run one forward pass and compare with the declared shape rule",
    response=CustomComponentTestResult,
    request=CustomComponentTestRequest,
)
planned(
    router,
    "POST",
    "/model-studio/custom-components/{component_id}/register",
    screen="ComponentLibrary",
    summary="'Register': make the draft available in the palette, validator and codegen",
    response=CustomComponent,
)
planned(
    router,
    "POST",
    "/model-graphs/{graph_id}/inspections",
    screen="TensorInspector",
    summary="'Run One Batch': run one batch through the graph and record per-node tensor statistics",
    request=InspectionRequest,
    status_code=202,
)
planned(
    router,
    "GET",
    "/model-graphs/{graph_id}/inspections",
    screen="TensorInspector",
    summary="NEW: the graph's inspections, latest first (the inspector opens on the latest)",
    response=list[Inspection],
)
planned(
    router,
    "GET",
    "/model-graphs/{graph_id}/inspections/{inspection_id}",
    screen="TensorInspector",
    summary="Status and per-node results of an inspection",
    response=Inspection,
)
planned(
    router,
    "GET",
    "/model-graphs/{graph_id}/inspections/{inspection_id}/attention",
    screen="TensorInspector",
    summary="Attention map of one head for one sample of an attention node",
    response=AttentionMap,
    query={
        "node": "str - node id",
        "head": "int - head index",
        "sample": "int - sample index in the batch",
        "query": "Literal['cls','mean'] - query token, default cls",
    },
)
planned(
    router,
    "GET",
    "/model-graphs/{graph_id}/live",
    screen="CoEditing",
    summary=(
        "WebSocket: live editing room (ops, presence, server validation, conflicts, saves); its first message, and "
        "a plain GET, is the room snapshot"
    ),
    response=LiveRoom,
    example=LiveRoom.EXAMPLE,
)
planned(
    router,
    "GET",
    "/model-graphs/{graph_id}/comments",
    screen="CoEditing",
    summary="Comment threads on a graph, with the open and resolved counts",
    response=GraphCommentList,
    query={"status": "Literal['open','resolved','all'] - default open"},
)
planned(
    router,
    "POST",
    "/model-graphs/{graph_id}/comments",
    screen="CoEditing",
    summary="Start a thread pinned to a node uid",
    response=GraphComment,
    request=GraphCommentInput,
    status_code=201,
)
planned(
    router,
    "POST",
    "/model-graphs/{graph_id}/comments/{comment_id}/replies",
    screen="CoEditing",
    summary="Reply to a thread",
    response=GraphCommentReply,
    request=GraphReplyInput,
    status_code=201,
)
planned(
    router,
    "PATCH",
    "/model-graphs/{graph_id}/comments/{comment_id}",
    screen="CoEditing",
    summary="Resolve or reopen a thread",
    response=GraphComment,
    request=GraphCommentPatch,
)
planned(
    router,
    "GET",
    "/model-graphs/{graph_id}/diff",
    screen="GraphDiff",
    summary="Structural diff between two revisions (nodes by uid, settings, edges, size deltas)",
    response=GraphDiff,
    query={"base": "str - revision hash", "head": "str - revision hash, or 'working' for the working copy"},
)
planned(
    router,
    "GET",
    "/model-graphs/{graph_id}/runs",
    screen="GraphDiff",
    summary="Pipeline runs that trained a revision of this graph, with headline metrics",
    response=list[GraphRun],
    query={"revision": "str | None - one revision hash; all when omitted"},
    example=[
        {
            **GraphRun.EXAMPLE,
            "execution_id": "2b7c1e90-4d3f-4a8e-b6c2-9f0e1d2a3b4c",
            "name": "Run #9",
            "revision": "sha256:0be2...",
            "started_at": "2026-12-09T12:00:00Z",
            "metrics": {"val_acc": 0.890},
        },
        GraphRun.EXAMPLE,
    ],
)
# The conversation of the Assistant design: a goal, the drafted pipeline (two steps accepted, one with a problem), a
# question about the red step and the proposed fix.
ASSISTANT_CONVERSATION_EXAMPLE: dict[str, Any] = {
    "id": "ac_91b2",
    "title": "retina-grading · new pipeline",
    "context_kind": "pipeline",
    "created_at": "2026-12-18T06:00:00Z",
    "updated_at": "2026-12-18T06:02:30Z",
    "messages": [
        {
            "id": "am_1",
            "role": "user",
            "text": "Classify retina images into 5 grades, I have 8k labelled images",
            "created_at": "2026-12-18T06:00:00Z",
            "proposals": [],
            "based_on": [],
            "suggestions": [],
        },
        {
            "id": "am_2",
            "role": "assistant",
            "text": "Here is a draft pipeline. Accept steps one by one or apply all from the banner.",
            "created_at": "2026-12-18T06:00:20Z",
            "proposals": [
                {
                    "id": "ap_1",
                    "kind": "draft_pipeline",
                    "title": "Retina grading pipeline",
                    "status": "partially_applied",
                    "steps": [
                        {
                            "id": "image_1",
                            "name": "Image folder",
                            "type": "dataset",
                            "summary": "var/data/fundus-2025",
                            "role": "source",
                            "config": {"dataset_id": "ds_fundus2025"},
                            "depends_on": [],
                            "action": "add",
                        },
                        {
                            "id": "clean_1",
                            "name": "Remove bad files",
                            "type": "preprocessing",
                            "summary": "corrupt · duplicates",
                            "role": "transform",
                            "config": {"drop_corrupt": True, "dedupe": True},
                            "depends_on": ["image_1"],
                            "action": "add",
                        },
                        {
                            "id": "resize_1",
                            "name": "Resize + augment",
                            "type": "preprocessing",
                            "summary": "224 × 224 · flip · RGB",
                            "role": "transform",
                            "config": {"image_size": 224, "hflip": True},
                            "depends_on": ["clean_1"],
                            "action": "add",
                        },
                        {
                            "id": "split_1",
                            "name": "Split",
                            "type": "preprocessing",
                            "summary": "stratified 80 / 10 / 10",
                            "role": "split",
                            "config": {"split": "stratified", "ratios": [0.8, 0.1, 0.1]},
                            "depends_on": ["resize_1"],
                            "action": "add",
                        },
                        {
                            "id": "finetune_1",
                            "name": "Fine-tune ResNet-18",
                            "type": "finetuning",
                            "summary": "ImageNet weights · 20 ep",
                            "role": "transform",
                            "config": {"model_name": "resnet18", "num_epochs": 20},
                            "depends_on": ["split_1"],
                            "action": "add",
                        },
                        {
                            "id": "evaluate_1",
                            "name": "Evaluate",
                            "type": "evaluation",
                            "summary": "test split · per class",
                            "role": "transform",
                            "config": {},
                            "depends_on": ["finetune_1"],
                            "action": "add",
                        },
                        {
                            "id": "quantize_1",
                            "name": "Int8 quantize",
                            "type": "optimization",
                            "summary": "dynamic · CPU",
                            "role": "transform",
                            "config": {"optimization_type": "quantization"},
                            "depends_on": ["evaluate_1"],
                            "action": "add",
                        },
                        {
                            "id": "deploy_1",
                            "name": "Deploy",
                            "type": "deployment",
                            "summary": "Docker model server",
                            "role": "output",
                            "config": {"deployment_target": "local"},
                            "depends_on": ["quantize_1"],
                            "action": "add",
                        },
                    ],
                    "applied_step_ids": ["image_1", "clean_1"],
                    "problems": [
                        {
                            "step_id": "finetune_1",
                            "message": "212 greyscale files; the model expects 3 channels",
                            "severity": "error",
                        }
                    ],
                    "rationale": "I picked ResNet-18 because 8k images is small for a ViT, and a "
                    "stratified split because the classes are uneven.",
                }
            ],
            "based_on": [
                {
                    "kind": "dataset",
                    "label": "fundus-2025 has 5 classes, imbalanced (Proliferative 3%)",
                    "dataset_id": "ds_fundus2025",
                    "files": None,
                }
            ],
            "suggestions": [],
        },
        {
            "id": "am_3",
            "role": "user",
            "text": "Why is the Fine-tune step red?",
            "created_at": "2026-12-18T06:02:00Z",
            "proposals": [],
            "based_on": [],
            "suggestions": [],
        },
        {
            "id": "am_4",
            "role": "assistant",
            "text": "The model expects 3-channel images, but 212 files in the dataset are greyscale (1 "
            "channel). Converting them to RGB in the Resize step fixes it.",
            "created_at": "2026-12-18T06:02:30Z",
            "proposals": [
                {
                    "id": "ap_2",
                    "kind": "fix",
                    "title": "Convert greyscale images to RGB",
                    "status": "pending",
                    "steps": [
                        {
                            "id": "resize_1",
                            "name": "Resize + augment",
                            "type": "preprocessing",
                            "summary": "224 × 224 · flip · RGB",
                            "role": "transform",
                            "config": {"image_size": 224, "hflip": True, "to_rgb": True},
                            "depends_on": ["clean_1"],
                            "action": "update",
                        }
                    ],
                    "applied_step_ids": [],
                    "problems": [],
                    "rationale": None,
                }
            ],
            "based_on": [
                {
                    "kind": "file_list",
                    "label": "212 greyscale files in fundus-2025",
                    "dataset_id": "ds_fundus2025",
                    "files": ["grade0/img_0012.png", "grade0/img_0187.png", "grade2/img_1043.png"],
                }
            ],
            "suggestions": ["Make it faster on CPU", "Add a sweep", "Explain this graph"],
        },
    ],
}


planned(
    router,
    "POST",
    "/assistant/conversations",
    screen="Assistant",
    summary="Start a conversation bound to a pipeline draft or a model graph",
    response=AssistantConversation,
    request=AssistantConversationInput,
    status_code=201,
)
planned(
    router,
    "GET",
    "/assistant/conversations/{conversation_id}",
    screen="Assistant",
    summary="A conversation with its messages and proposals",
    response=AssistantConversation,
    example=ASSISTANT_CONVERSATION_EXAMPLE,
)
planned(
    router,
    "POST",
    "/assistant/conversations/{conversation_id}/messages",
    screen="Assistant",
    summary="Send a user message with the current canvas state; returns the assistant reply",
    response=AssistantMessage,
    request=AssistantMessageInput,
    status_code=201,
)
planned(
    router,
    "PATCH",
    "/assistant/conversations/{conversation_id}/proposals/{proposal_id}",
    screen="Assistant",
    summary="Record that a proposal (or some of its steps) was applied or discarded",
    response=AssistantProposal,
    request=AssistantProposalPatch,
)
