"""Request and response models of custom Model Studio components."""

from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Literal

from pydantic import Field

from backend.api.schemas.base import Contract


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
