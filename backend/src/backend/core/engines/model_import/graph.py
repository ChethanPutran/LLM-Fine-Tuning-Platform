"""A recorded trace (``tracer.record``) as an MGIR package, with the weight bindings of its nodes.

Every recorded call becomes one node: a library component when ``mapping`` has one that rebuilds it exactly and all
its tensor inputs come from the graph, otherwise an external node (``core.external.Module*``) that keeps its weight
count and recorded output type. Nodes whose results never reach a graph output are left out. A binding maps each
weight of a component node (``<node id>.<name>``, the generated module's ``state_dict`` key) to the original model's
key and shape, so the import can copy the weights.
"""

from __future__ import annotations

import keyword
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

import torch
from torch import nn

from backend.core.engines.model_import.mapping import IDENTITY, PASSTHROUGH, function_op, module_op
from backend.core.engines.model_import.tracer import GRAPH_INPUT, Call, Source, Trace
from backend.core.engines.model_studio.components import get_component
from backend.core.engines.model_studio.external import (
    BATCH_MARK,
    EXTRA_KEY,
    MAX_INPUTS,
    SEQUENCE_MARK,
    component_id,
    input_ports,
)
from backend.core.engines.model_studio.mgir import RESERVED_IDS

GAP = 110  # vertical spacing of the default layout, as the templates use
MAX_ID = 64
MAX_LABEL = 60


@dataclass
class Dims:
    """Example sizes the model was run with, and the symbols they stand for in the graph."""

    batch: int
    sequence: int | None = None
    batch_example: int = 8
    sequence_example: int | None = None


@dataclass
class BuiltGraph:
    package: dict[str, Any]
    bindings: dict[str, list[Any]]  # graph state key -> [original key, shape]
    visual_nodes: int = 0
    opaque_nodes: int = 0
    opaque_classes: Counter[str] = field(default_factory=Counter)
    hidden_edges: int = 0  # connections an external node cannot show (more than MAX_INPUTS, or a second output)
    head: dict[str, Any] | None = None  # the node feeding the first output, when it is a Linear


def _identifier(text: str, taken: set[str]) -> str:
    base = re.sub(r"[^a-z0-9_]+", "_", text.lower()).strip("_") or "node"
    if base[0].isdigit():
        base = f"n_{base}"
    base = base[:MAX_ID]
    if keyword.iskeyword(base) or base in RESERVED_IDS:
        base = f"{base[: MAX_ID - 5]}_node"
    candidate, i = base, 2
    while candidate in taken:
        suffix = f"_{i}"
        candidate, i = f"{base[: MAX_ID - len(suffix)]}{suffix}", i + 1
    taken.add(candidate)
    return candidate


def _marked(shape: torch.Size, dims: Dims) -> list[int]:
    out = []
    for axis, size in enumerate(shape):
        if axis == 0 and size == dims.batch:
            out.append(BATCH_MARK)
        elif dims.sequence is not None and size == dims.sequence:
            out.append(SEQUENCE_MARK)
        else:
            out.append(int(size))
    return out


def _symbolic(shape: torch.Size, dims: Dims) -> list[int | str]:
    marks: dict[int, str] = {BATCH_MARK: "B", SEQUENCE_MARK: "T"}
    return [marks.get(v, v) for v in _marked(shape, dims)]


def _dtype(tensor: torch.Tensor) -> str:
    return str(tensor.dtype).removeprefix("torch.")


def _label(text: str) -> str:
    return text if len(text) <= MAX_LABEL else text[: MAX_LABEL - 1] + "…"


class _Builder:
    def __init__(self, trace: Trace, dims: Dims) -> None:
        self.trace = trace
        self.dims = dims
        self.taken: set[str] = set(trace.inputs)
        self.nodes: dict[int, dict[str, Any]] = {}  # call index -> node
        self.ports: dict[int, list[str | None]] = {}  # call index -> endpoint per output
        self.edges: list[tuple[str, str, int]] = []  # src, dst, consumer call index
        self.aliases: dict[int, Source] = {}  # identity calls: their output is their input
        self.result = BuiltGraph(package={}, bindings={})

    def endpoint(self, source: Source) -> str | None:
        while source.call in self.aliases:
            source = self.aliases[source.call]
        if source.call == GRAPH_INPUT:
            return f"$in:{source.name}"
        ports = self.ports.get(source.call, [])
        return ports[source.index] if source.index < len(ports) else None

    def mapped(self, call: Call) -> tuple[str, dict[str, Any]] | None:
        if call.kind == "module":
            assert call.module is not None
            found = module_op(call.module)
        else:
            if call.target in PASSTHROUGH and len(call.inputs) == 1:
                return IDENTITY, {}
            found = function_op(call.target, call.args, call.kwargs, len(call.inputs), call.tensor_args)
        if found is None or found[0] == IDENTITY:
            return found
        component = get_component(found[0])
        if component is None or len(component.inputs) != len(call.inputs) or call.tensor_args != len(call.inputs):
            return None
        return found

    def add(self, index: int, call: Call) -> None:
        mapped = self.mapped(call)
        if mapped is not None and mapped[0] == IDENTITY:
            if len(call.inputs) == 1:
                self.aliases[index] = call.inputs[0]
                return
            mapped = None
        node_id = _identifier(call.target if call.kind == "module" else f"{call.target.strip('_')}", self.taken)
        if mapped is not None:
            op, params = mapped
            component = get_component(op)
            assert component is not None
            ports = [p.name for p in component.inputs]
            self.ports[index] = [f"{node_id}:{port}" for port in component.outputs[: len(call.outputs)]]
            label = type(call.module).__name__ if call.module is not None else component.label
            node: dict[str, Any] = {"id": node_id, "uid": node_id, "op": op, "params": params, "label": _label(label)}
            if call.module is not None:
                self._bind(node_id, call.target, call.module)
            self.result.visual_nodes += 1
        else:
            ports, node = self._external(node_id, call)
            self.ports[index] = [f"{node_id}:out"] + [None] * (len(call.outputs) - 1)
        self.nodes[index] = node
        for port, source in zip(ports, call.inputs, strict=False):
            src = self.endpoint(source)
            if src is None:
                self.result.hidden_edges += 1
                continue
            self.edges.append((src, f"{node_id}:{port}", index))

    def _external(self, node_id: str, call: Call) -> tuple[list[str], dict[str, Any]]:
        count = min(len(call.inputs), MAX_INPUTS)
        self.result.hidden_edges += len(call.inputs) - count
        name = type(call.module).__name__ if call.module is not None else call.target
        weights = call.absorbed + (sum(p.numel() for p in call.module.parameters()) if call.module is not None else 0)
        first = call.outputs[0]
        node = {
            "id": node_id,
            "uid": node_id,
            "op": component_id(count),
            "params": {"parameters": weights, "out_shape": _marked(first.shape, self.dims), "out_dtype": _dtype(first)},
            "label": _label(f"External: {name}"),
            EXTRA_KEY: {
                "kind": "import",
                "class": f"{type(call.module).__module__}.{name}" if call.module is not None else name,
                "path": call.target if call.module is not None else None,
            },
        }
        self.result.opaque_nodes += 1
        self.result.opaque_classes[name] += 1
        return input_ports(count)[: len(call.inputs)], node

    def _bind(self, node_id: str, path: str, module: nn.Module) -> None:
        for key, tensor in module.state_dict(keep_vars=True).items():
            original = f"{path}.{key}" if path else key
            self.result.bindings[f"{node_id}.{key}"] = [original, list(tensor.shape)]

    def outputs(self) -> list[tuple[str, str]]:
        found = []
        for name, source in self.trace.outputs.items():
            src = self.endpoint(source)
            if src is not None:
                found.append((_identifier(name, set()), src))
        return found

    def reachable(self, outputs: list[tuple[str, str]]) -> set[str]:
        """Node ids from which a graph output can be reached."""
        feeds: dict[str, list[str]] = {}
        for src, dst, _ in self.edges:
            feeds.setdefault(dst.split(":", 1)[0], []).append(src.split(":", 1)[0])
        seen: set[str] = set()
        frontier = [src.split(":", 1)[0] for _, src in outputs]
        while frontier:
            node = frontier.pop()
            if node in seen or node == "$in":
                continue
            seen.add(node)
            frontier.extend(feeds.get(node, []))
        return seen


def build(trace: Trace, dims: Dims, name: str) -> BuiltGraph:
    """The MGIR package of a trace; raises ValueError when no graph output can be reached from the inputs."""
    builder = _Builder(trace, dims)
    for index, call in enumerate(trace.calls):
        builder.add(index, call)
    outputs = builder.outputs()
    if not outputs:
        raise ValueError("None of the model's outputs depends on its inputs as recorded; it cannot be shown as a graph")
    keep = builder.reachable(outputs)
    nodes = [node for node in builder.nodes.values() if node["id"] in keep]
    result = builder.result
    result.visual_nodes = sum(1 for n in nodes if EXTRA_KEY not in n)
    result.opaque_nodes = len(nodes) - result.visual_nodes
    result.opaque_classes = Counter(n["label"].removeprefix("External: ") for n in nodes if EXTRA_KEY in n)
    result.bindings = {k: v for k, v in result.bindings.items() if k.split(".", 1)[0] in keep}
    edges = [{"src": s, "dst": d} for s, d, _ in builder.edges if d.split(":", 1)[0] in keep]
    edges += [{"src": src, "dst": f"$out:{out}"} for out, src in outputs]
    head_src = outputs[0][1].split(":", 1)[0]
    head = next((n for n in nodes if n["id"] == head_src and n["op"] == "core.nn.Linear@1"), None)
    result.head = head
    symbols: dict[str, Any] = {"B": {"kind": "batch", "min": 1, "example": dims.batch_example}}
    if dims.sequence is not None:
        symbols["T"] = {"kind": "seq", "min": 1, "example": dims.sequence_example or dims.sequence}
    layout: dict[str, list[int]] = {f"$in:{n}": [0, 0] for n in trace.inputs}
    for i, node in enumerate(nodes, start=1):
        layout[node["id"]] = [0, i * GAP]
    for out, _ in outputs:
        layout[f"$out:{out}"] = [0, (len(nodes) + 1) * GAP]
    result.package = {
        "kind": "model_package",
        "name": name,
        "symbols": symbols,
        "definitions": {
            "Model": {
                "doc": f"Imported from {name}.",
                "inputs": [
                    {"name": n, "type": {"dtype": _dtype(t), "shape": _symbolic(t.shape, dims)}}
                    for n, t in trace.inputs.items()
                ],
                "outputs": [{"name": out} for out, _ in outputs],
                "nodes": nodes,
                "edges": edges,
            }
        },
        "submodels": {"model": {"definition": "Model"}},
        "layout": {"Model": layout},
    }
    return result
