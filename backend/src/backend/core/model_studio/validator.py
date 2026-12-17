"""Graph validation (module C, d09 §11): structure, parameters, shapes and dtypes, and a resource estimate.

``analyze`` runs the passes in order and keeps going after errors, so one bad node does not hide problems elsewhere;
nodes downstream of a node that could not be analysed get unknown types and are skipped. The result feeds both the
editor (diagnostics, edge shapes) and code generation (resolved parameters, statement order).
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any

from backend.core.model_studio.components import Component, ParamError, get_component, normalize_params
from backend.core.model_studio.config import MODEL_STUDIO, ModelStudioConfig
from backend.core.model_studio.expressions import ExpressionError, evaluate, is_expression
from backend.core.model_studio.mgir import Definition, ModelPackage, Node, content_hash
from backend.core.model_studio.shapes import DTYPES, ShapeEnv, ShapeError, TensorType, describe

GRAPH_IN = "$in"
GRAPH_OUT = "$out"


@dataclass
class Diagnostic:
    code: str
    message: str
    severity: str = "error"
    node: str | None = None
    port: str | None = None
    param: str | None = None
    edge: int | None = None
    fixes: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None and v != []}


@dataclass
class Endpoint:
    node: str  # node id, or "$in" / "$out"
    port: str

    @property
    def key(self) -> tuple[str, str]:
        return (self.node, self.port)


@dataclass
class Analysis:
    package: ModelPackage
    definition_name: str = ""
    definition: Definition | None = None
    env: ShapeEnv = field(default_factory=ShapeEnv)
    order: list[Node] = field(default_factory=list)
    components: dict[str, Component] = field(default_factory=dict)
    params: dict[str, dict[str, Any]] = field(default_factory=dict)
    inputs_of: dict[str, dict[str, Endpoint]] = field(default_factory=dict)  # node -> port -> source
    output_sources: dict[str, Endpoint] = field(default_factory=dict)  # graph output -> source
    used_outputs: set[tuple[str, str]] = field(default_factory=set)
    types: dict[tuple[str, str], TensorType] = field(default_factory=dict)
    edges: list[tuple[Endpoint, Endpoint] | None] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    param_counts: dict[str, int] = field(default_factory=dict)

    @property
    def errors(self) -> list[Diagnostic]:
        return [d for d in self.diagnostics if d.severity == "error"]

    def add(self, code: str, message: str, **where: Any) -> None:
        severity = "warning" if code.startswith("W-") else ("info" if code.startswith("I-") else "error")
        self.diagnostics.append(Diagnostic(code, message, severity=severity, **where))


def analyze(package: ModelPackage, config: ModelStudioConfig = MODEL_STUDIO) -> Analysis:
    a = Analysis(package=package)
    try:
        a.definition_name, a.definition = package.main_definition()
    except ValueError as exc:
        a.add("E-STRUCT-000", str(exc))
        return a
    definition = a.definition
    if len(definition.nodes) > config.max_nodes or len(definition.edges) > config.max_edges:
        a.add("E-LIMIT-001", f"Graphs are limited to {config.max_nodes} nodes and {config.max_edges} edges")
        return a
    a.env = ShapeEnv.from_symbols(package.symbols, config.default_batch_example)
    bindings = _bind_definition_params(a, package, definition)
    _check_structure(a, definition)
    _resolve_params(a, definition, bindings)
    _infer(a, definition)
    _summarise(a)
    return a


# ------------------------------------------------------------------------------------------------------------------
# P1 structure
# ------------------------------------------------------------------------------------------------------------------


def _bind_definition_params(a: Analysis, package: ModelPackage, definition: Definition) -> dict[str, Any]:
    sub = package.submodels.get("model") or next(iter(package.submodels.values()))
    values: dict[str, Any] = {}
    for decl in definition.params:
        name = decl.get("name")
        if not isinstance(name, str):
            a.add("E-PARAM-001", "A definition parameter has no name")
            continue
        if name in sub.args:
            values[name] = sub.args[name]
        elif "default" in decl:
            values[name] = decl["default"]
        else:
            a.add("E-PARAM-001", f"Definition parameter '{name}' has no value and no default", param=name)
    return values


def _parse_endpoint(text: str) -> Endpoint | None:
    if ":" not in text:
        return None
    node, port = text.split(":", 1)
    return Endpoint(node, port) if node and port else None


def _check_structure(a: Analysis, definition: Definition) -> None:
    nodes: dict[str, Node] = {}
    input_names = {p.name for p in definition.inputs}
    output_names = {p.name for p in definition.outputs}
    for p in definition.inputs:
        if p.type is None:
            a.add("E-STRUCT-009", f"Graph input '{p.name}' needs a declared dtype and shape", port=p.name)
        elif p.type.dtype not in DTYPES:
            a.add("E-DTYPE-002", f"Graph input '{p.name}' has unknown dtype '{p.type.dtype}'", port=p.name)
    for node in definition.nodes:
        if node.id in nodes:
            a.add("E-STRUCT-006", f"Two nodes are named '{node.id}'; node ids must be unique", node=node.id)
            continue
        if node.id in input_names or node.id in output_names:
            a.add("E-STRUCT-006", f"Node '{node.id}' has the same name as a graph input or output", node=node.id)
        nodes[node.id] = node
        component = get_component(node.op)
        if component is None:
            hint = " (subgraph instances arrive in a later version)" if node.op in a.package.definitions else ""
            a.add("E-STRUCT-007", f"Unknown component '{node.op}'{hint}", node=node.id)
            continue
        a.components[node.id] = component
        if node.enabled_if or node.shares:
            a.add("E-STRUCT-008", "enabled_if and shares are not supported yet", node=node.id)

    def port_exists(ep: Endpoint, as_source: bool) -> bool:
        if ep.node == GRAPH_IN:
            return as_source and ep.port in input_names
        if ep.node == GRAPH_OUT:
            return not as_source and ep.port in output_names
        comp = a.components.get(ep.node)
        if comp is None:
            return ep.node in nodes  # unknown component: already reported
        names = comp.outputs if as_source else [p.name for p in comp.inputs]
        return ep.port in names

    fan_in: dict[tuple[str, str], int] = defaultdict(int)
    for index, edge in enumerate(definition.edges):
        src, dst = _parse_endpoint(edge.src), _parse_endpoint(edge.dst)
        if src is None or dst is None:
            a.add("E-STRUCT-002", f"Edge {edge.src} → {edge.dst} is not in 'node:port' form", edge=index)
            a.edges.append(None)
            continue
        bad = [ep for ep, as_src in ((src, True), (dst, False)) if not port_exists(ep, as_src)]
        if bad:
            ep = bad[0]
            what = "node" if ep.node not in nodes and ep.node not in (GRAPH_IN, GRAPH_OUT) else "port"
            a.add(
                "E-STRUCT-002",
                f"Edge {edge.src} → {edge.dst} refers to a missing {what} '{ep.node}:{ep.port}'",
                edge=index,
                node=ep.node if ep.node in nodes else None,
            )
            a.edges.append(None)
            continue
        fan_in[dst.key] += 1
        if fan_in[dst.key] > 1:
            a.add(
                "E-STRUCT-005",
                f"Input {dst.node}:{dst.port} has more than one incoming edge",
                edge=index,
                node=dst.node if dst.node != GRAPH_OUT else None,
                port=dst.port,
            )
            a.edges.append(None)
            continue
        a.edges.append((src, dst))
        a.used_outputs.add(src.key)
        if dst.node == GRAPH_OUT:
            a.output_sources[dst.port] = src
        else:
            a.inputs_of.setdefault(dst.node, {})[dst.port] = src

    for node_id, comp in a.components.items():
        connected = a.inputs_of.get(node_id, {})
        for port in comp.inputs:
            if port.name not in connected:
                a.add(
                    "E-STRUCT-004",
                    f"Input '{port.name}' of {node_id} ({comp.label}) is not connected",
                    node=node_id,
                    port=port.name,
                )
    for name in output_names - set(a.output_sources):
        a.add("E-STRUCT-003", f"Graph output '{name}' is not connected to anything", port=name)
    if not definition.outputs:
        a.add("E-STRUCT-003", "The graph has no outputs; add one and connect the last node to it")

    a.order = _topological_order(a, definition, nodes)
    _dead_nodes(a, definition)


def _topological_order(a: Analysis, definition: Definition, nodes: dict[str, Node]) -> list[Node]:
    indegree = {n: 0 for n in nodes}
    children: dict[str, list[str]] = defaultdict(list)
    for pair in a.edges:
        if pair and pair[0].node in nodes and pair[1].node in nodes:
            indegree[pair[1].node] += 1
            children[pair[0].node].append(pair[1].node)
    position = {n.id: i for i, n in enumerate(definition.nodes)}
    ready = deque(sorted((n for n, d in indegree.items() if d == 0), key=position.__getitem__))
    order: list[Node] = []
    while ready:
        current = ready.popleft()
        order.append(nodes[current])
        for child in sorted(children[current], key=position.__getitem__):
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
    if len(order) < len(nodes):
        cyclic = sorted(n for n, d in indegree.items() if d > 0)
        a.add(
            "E-STRUCT-001",
            f"The graph has a cycle through {', '.join(cyclic)}; recurrence must use an RNN node",
            node=cyclic[0],
        )
    return order


def _dead_nodes(a: Analysis, definition: Definition) -> None:
    reaches_output = set()
    frontier = [src.node for src in a.output_sources.values()]
    while frontier:
        n = frontier.pop()
        if n in reaches_output or n == GRAPH_IN:
            continue
        reaches_output.add(n)
        frontier.extend(src.node for src in a.inputs_of.get(n, {}).values())
    for node in definition.nodes:
        if node.id in a.components and node.id not in reaches_output:
            a.add("W-STRUCT-101", f"{node.id} does not contribute to any graph output", node=node.id)


# ------------------------------------------------------------------------------------------------------------------
# P2 parameters
# ------------------------------------------------------------------------------------------------------------------


def _resolve_params(a: Analysis, definition: Definition, bindings: dict[str, Any]) -> None:
    for node in definition.nodes:
        comp = a.components.get(node.id)
        if comp is None:
            continue
        raw: dict[str, Any] = {}
        failed = False
        for name, value in node.params.items():
            if is_expression(value):
                try:
                    raw[name] = evaluate(str(value), bindings)
                except ExpressionError as exc:
                    a.add("E-PARAM-001", f"{node.id}.{name}: {exc}", node=node.id, param=name)
                    failed = True
            else:
                raw[name] = value
        if failed:
            continue
        try:
            params = normalize_params(comp, raw)
        except ParamError as exc:
            a.add("E-PARAM-001", f"{node.id} ({comp.label}): {exc}", node=node.id, param=exc.param)
            continue
        ok = True
        for check, message, param in comp.checks:
            if not check(params):
                a.add("E-PARAM-002", f"{node.id} ({comp.label}): {message}", node=node.id, param=param)
                ok = False
        if ok:
            a.params[node.id] = params
            a.param_counts[node.id] = comp.count(params)


# ------------------------------------------------------------------------------------------------------------------
# P3 types and shapes
# ------------------------------------------------------------------------------------------------------------------


def _infer(a: Analysis, definition: Definition) -> None:
    for port in definition.inputs:
        if port.type is None or port.type.dtype not in DTYPES:
            continue
        try:
            a.types[(GRAPH_IN, port.name)] = TensorType(port.type.dtype, tuple(a.env.dim(d) for d in port.type.shape))
        except ShapeError as exc:
            a.add(exc.code, f"Graph input '{port.name}': {exc.message}", port=port.name)
    for node in a.order:
        comp, params = a.components.get(node.id), a.params.get(node.id)
        if comp is None or params is None:
            continue
        sources = a.inputs_of.get(node.id, {})
        inputs: dict[str, TensorType] = {}
        for spec in comp.inputs:
            src = sources.get(spec.name)
            if src is None or src.key not in a.types:
                break
            inputs[spec.name] = a.types[src.key]
        else:
            before = len(a.env.assumptions)
            try:
                outputs = comp.rule(a.env, params, inputs)
            except ShapeError as exc:
                fixes = [dict(f.to_dict(), op={**f.op, "node": node.id}) for f in exc.fixes]
                a.add(exc.code, f"{node.id} ({comp.label}): {exc.message}", node=node.id, port=exc.port, fixes=fixes)
                continue
            for out_port, t in outputs.items():
                a.types[(node.id, out_port)] = t
            for lhs, rhs, where in a.env.assumptions[before:]:
                a.add(
                    "W-SHAPE-101",
                    f"{node.id}: assumed {lhs} == {rhs} ({where}); it cannot be checked statically",
                    node=node.id,
                )


# ------------------------------------------------------------------------------------------------------------------
# P6 resource estimate and report
# ------------------------------------------------------------------------------------------------------------------


def _summarise(a: Analysis) -> None:
    if not a.param_counts and not a.components:
        a.add("I-GRAPH-001", "The graph is empty: drag components from the palette onto the canvas")


def report(a: Analysis, config: ModelStudioConfig = MODEL_STUDIO) -> dict[str, Any]:
    """JSON report for the editor."""
    env = a.env
    total_params = sum(a.param_counts.values())
    activation_elements = 0
    activations_known = True
    node_info: dict[str, Any] = {}
    for node_id, comp in a.components.items():
        outputs = {}
        for port in comp.outputs:
            t = a.types.get((node_id, port))
            if t is None:
                continue
            outputs[port] = describe(env, t)
            n = env.numel(t)
            if n is None:
                activations_known = False
            else:
                activation_elements += n
        node_info[node_id] = {
            "component": comp.ref,
            "label": comp.label,
            "params": a.param_counts.get(node_id),
            "outputs": outputs,
            "resolved_params": _jsonable(a.params.get(node_id)),
        }
    edges = []
    for index, pair in enumerate(a.edges):
        if pair is None:
            continue
        src, dst = pair
        t = a.types.get(src.key)
        edges.append(
            {
                "index": index,
                "src": f"{src.node}:{src.port}",
                "dst": f"{dst.node}:{dst.port}",
                "type": describe(env, t) if t else None,
            }
        )
    graph_outputs = {
        name: describe(env, a.types[src.key]) for name, src in a.output_sources.items() if src.key in a.types
    }
    graph_inputs = {port: describe(env, t) for (node, port), t in a.types.items() if node == GRAPH_IN}
    weights = total_params * config.param_bytes
    act_bytes = activation_elements * 4 if activations_known else None
    batch = env.examples.get(env.symbols["B"]) if "B" in env.symbols else None
    return {
        "valid": not a.errors,
        "content_hash": content_hash(a.package),
        "definition": a.definition_name,
        "diagnostics": [d.to_dict() for d in a.diagnostics],
        "counts": {
            "errors": len(a.errors),
            "warnings": sum(1 for d in a.diagnostics if d.severity == "warning"),
        },
        "nodes": node_info,
        "edges": edges,
        "inputs": graph_inputs,
        "outputs": graph_outputs,
        "symbols": {str(s): v for s, v in env.examples.items()},
        "summary": {
            "parameters": total_params,
            "weights_bytes": weights,
            "activation_bytes": act_bytes,
            "training_bytes_estimate": (
                total_params * (config.param_bytes * 2 + config.adam_state_bytes) + 2 * act_bytes
                if act_bytes is not None
                else None
            ),
            "batch_example": batch,
            "note": "Estimate: fp32 weights, gradients and AdamW state, forward activations at the example "
            "symbol values, doubled for backward. The dry-run measures shapes exactly.",
        },
    }


def _jsonable(params: dict[str, Any] | None) -> dict[str, Any] | None:
    if params is None:
        return None
    return {k: list(v) if isinstance(v, tuple) else v for k, v in params.items()}
