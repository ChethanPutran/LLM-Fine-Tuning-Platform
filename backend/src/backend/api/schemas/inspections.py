"""Request and response models of the tensor inspector."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, ClassVar, Literal

from pydantic import Field

from backend.api.schemas.base import Contract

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
