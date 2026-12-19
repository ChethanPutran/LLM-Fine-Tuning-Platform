"""Planned contracts: studio screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from fastapi import APIRouter
from pydantic import Field

from backend.api.planned.base import planned
from backend.api.schemas.base import Contract
from backend.api.schemas.custom_components import (
    CustomComponent,
    CustomComponentInput,
    CustomComponentTestRequest,
    CustomComponentTestResult,
    CustomParam,
    CustomPort,
)
from backend.api.schemas.graph_comments import (
    GraphComment,
    GraphCommentInput,
    GraphCommentList,
    GraphCommentPatch,
    GraphCommentReply,
    GraphParticipant,
    GraphReplyInput,
)
from backend.api.schemas.inspections import (
    AttentionMap,
    Inspection,
    InspectionEdge,
    InspectionRequest,
    NodeInspection,
    TensorStats,
)
from backend.api.schemas.model_studio import (
    DiffEdge,
    DiffNode,
    DiffSize,
    GraphChange,
    GraphDiff,
    GraphRevision,
    GraphRun,
)

router = APIRouter()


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
