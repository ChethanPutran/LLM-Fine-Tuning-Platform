"""Starter graphs for the template gallery (d10 §12.1); also the reference set for tests (d19 §2.5)."""

from __future__ import annotations

from typing import Any

GAP = 110  # vertical spacing used for the default layout


def _chain(
    name: str,
    inputs: list[dict[str, Any]],
    output: str,
    nodes: list[tuple[str, str, dict[str, Any]]],
    extra_edges: list[tuple[str, str]] | None = None,
    skip_chain: set[str] | None = None,
    symbols: dict[str, Any] | None = None,
    doc: str = "",
    offsets: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Build a package whose nodes form a chain from the first input, plus extra edges (residuals)."""
    skip_chain = skip_chain or set()
    offsets = offsets or {}
    edges: list[dict[str, str]] = []
    previous = f"$in:{inputs[0]['name']}"
    for node_id, _, _ in nodes:
        if node_id not in skip_chain:
            edges.append({"src": previous, "dst": f"{node_id}:{'a' if node_id in _binary_ids(nodes) else 'x'}"})
        previous = f"{node_id}:out"
    edges.append({"src": previous, "dst": f"$out:{output}"})
    for src, dst in extra_edges or []:
        edges.append({"src": src, "dst": dst})
    layout: dict[str, list[int]] = {f"$in:{p['name']}": [0, 0] for p in inputs}
    for i, (node_id, _, _) in enumerate(nodes, start=1):
        layout[node_id] = [offsets.get(node_id, 0), i * GAP]
    layout[f"$out:{output}"] = [0, (len(nodes) + 1) * GAP]
    return {
        "mgir_version": "0.1.0",
        "kind": "model_package",
        "name": name,
        "symbols": symbols or {"B": {"kind": "batch", "min": 1, "example": 8}},
        "definitions": {
            "Model": {
                "doc": doc,
                "inputs": inputs,
                "outputs": [{"name": output}],
                "nodes": [{"id": i, "uid": i, "op": op, "params": p} for i, op, p in nodes],
                "edges": edges,
            }
        },
        "submodels": {"model": {"definition": "Model"}},
        "layout": {"Model": layout},
    }


def _binary_ids(nodes: list[tuple[str, str, dict[str, Any]]]) -> set[str]:
    return {i for i, op, _ in nodes if op.startswith("core.math.")}


def _templates() -> list[dict[str, Any]]:
    mlp = _chain(
        "mlp_regressor",
        [{"name": "x", "type": {"dtype": "float32", "shape": ["B", 16]}}],
        "y",
        [
            ("fc1", "core.nn.Linear@1", {"in_features": 16, "out_features": 64}),
            ("act1", "core.act.ReLU@1", {}),
            ("drop", "core.nn.Dropout@1", {"p": 0.1}),
            ("fc2", "core.nn.Linear@1", {"in_features": 64, "out_features": 64}),
            ("act2", "core.act.ReLU@1", {}),
            ("head", "core.nn.Linear@1", {"in_features": 64, "out_features": 1}),
        ],
        doc="Two hidden layers for tabular regression.",
    )
    cnn = _chain(
        "small_resnet_cnn",
        [{"name": "x", "type": {"dtype": "float32", "shape": ["B", 3, "H", "W"]}}],
        "logits",
        [
            ("stem", "core.nn.Conv2d@1", {"in_channels": 3, "out_channels": 32, "kernel_size": 3, "padding": 1}),
            ("stem_bn", "core.nn.BatchNorm2d@1", {"num_features": 32}),
            ("stem_act", "core.act.ReLU@1", {}),
            (
                "conv1",
                "core.nn.Conv2d@1",
                {"in_channels": 32, "out_channels": 32, "kernel_size": 3, "padding": 1, "bias": False},
            ),
            ("bn1", "core.nn.BatchNorm2d@1", {"num_features": 32}),
            ("act1", "core.act.ReLU@1", {}),
            (
                "conv2",
                "core.nn.Conv2d@1",
                {"in_channels": 32, "out_channels": 32, "kernel_size": 3, "padding": 1, "bias": False},
            ),
            ("bn2", "core.nn.BatchNorm2d@1", {"num_features": 32}),
            ("residual", "core.math.add@1", {}),
            ("act2", "core.act.ReLU@1", {}),
            ("pool", "core.nn.MaxPool2d@1", {"kernel_size": 2}),
            ("gap", "core.nn.AdaptiveAvgPool2d@1", {"output_size": 1}),
            ("flatten", "core.tensor.Flatten@1", {}),
            ("head", "core.nn.Linear@1", {"in_features": 32, "out_features": 10}),
        ],
        extra_edges=[("stem_act:out", "residual:b")],
        symbols={
            "B": {"kind": "batch", "min": 1, "example": 8},
            "H": {"kind": "spatial", "min": 1, "example": 32},
            "W": {"kind": "spatial", "min": 1, "example": 32},
        },
        doc="Conv stem, one residual block, pooling and a linear classifier (CIFAR-10 sized).",
        offsets={"conv1": -170, "bn1": -170, "act1": -170, "conv2": -170, "bn2": -170},
    )
    lstm = _chain(
        "lstm_sequence_classifier",
        [{"name": "x", "type": {"dtype": "float32", "shape": ["B", "T", 32]}}],
        "logits",
        [
            ("lstm", "core.nn.LSTM@1", {"input_size": 32, "hidden_size": 64}),
            ("last", "core.tensor.select@1", {"dim": 1, "index": -1}),
            ("head", "core.nn.Linear@1", {"in_features": 64, "out_features": 5}),
        ],
        symbols={"B": {"kind": "batch", "min": 1, "example": 8}, "T": {"kind": "seq", "min": 1, "example": 50}},
        doc="LSTM over a feature sequence; the last time step is classified.",
    )
    transformer = _chain(
        "transformer_text_classifier",
        [{"name": "tokens", "type": {"dtype": "int64", "shape": ["B", "T"]}}],
        "logits",
        [
            ("embed", "core.nn.Embedding@1", {"num_embeddings": 8000, "embedding_dim": 128}),
            ("block1", "core.attn.TransformerEncoderLayer@1", {"d_model": 128, "nhead": 4, "dim_feedforward": 512}),
            ("block2", "core.attn.TransformerEncoderLayer@1", {"d_model": 128, "nhead": 4, "dim_feedforward": 512}),
            ("norm", "core.nn.LayerNorm@1", {"normalized_shape": 128}),
            ("pool", "core.tensor.mean@1", {"dim": 1}),
            ("head", "core.nn.Linear@1", {"in_features": 128, "out_features": 2}),
        ],
        symbols={"B": {"kind": "batch", "min": 1, "example": 8}, "T": {"kind": "seq", "min": 1, "example": 128}},
        doc="Token embedding, two pre-norm Transformer encoder layers, mean pooling and a classifier.",
    )
    return [
        {"id": "mlp_regressor", "name": "MLP regressor", "task": "Tabular regression", "package": mlp},
        {
            "id": "small_resnet_cnn",
            "name": "Small CNN with a residual block",
            "task": "Image classification",
            "package": cnn,
        },
        {
            "id": "lstm_sequence_classifier",
            "name": "LSTM sequence classifier",
            "task": "Sequence classification",
            "package": lstm,
        },
        {
            "id": "transformer_text_classifier",
            "name": "Transformer text classifier",
            "task": "Text classification",
            "package": transformer,
        },
        {
            "id": "blank",
            "name": "Blank graph",
            "task": "Start from scratch",
            "package": _chain(
                "my_model",
                [{"name": "x", "type": {"dtype": "float32", "shape": ["B", 16]}}],
                "y",
                [("fc", "core.nn.Linear@1", {"in_features": 16, "out_features": 1})],
            ),
        },
    ]


TEMPLATES = _templates()


def get_template(template_id: str) -> dict[str, Any] | None:
    return next((t for t in TEMPLATES if t["id"] == template_id), None)
