"""Structural diff of two model-graph revisions (the GraphDiff screen, d21).

Nodes are matched by ``uid`` (the id when a node has none), per definition, so renaming a node or moving it in the
layout is not an add plus a remove. Only semantic content is compared (op, parameters, ``enabled_if``, ``shares``, id
and wiring); display labels, notes and the layout are not part of a revision's content hash (d09 §5.1) and are ignored.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Any

from backend.core.engines.model_studio.components import get_component
from backend.core.engines.model_studio.mgir import Definition, ModelPackage, Node
from backend.core.engines.model_studio.validator import analyze, report

GRAPH_PORT_PREFIX = "$"  # $in:x and $out:y are the definition's own inputs and outputs
DETAIL_PARAMS = 3  # parameters shown in a node's one-line detail
NODE_STATUSES = ("added", "removed", "changed", "unchanged")
SEMANTIC_FIELDS = ("op", "enabled_if", "shares")


def _key(node: Node) -> str:
    return node.uid or node.id


def node_label(node: Node) -> str:
    """The name a node is shown with: its label, else its component's, else its id."""
    if node.label:
        return node.label
    component = get_component(node.op)
    return component.label if component is not None else node.id


def _text(value: Any) -> str:
    return value if isinstance(value, str) else json.dumps(value)


def _detail(node: Node) -> str:
    shown = [f"{k} {_text(v)}" for k, v in list(node.params.items())[:DETAIL_PARAMS]]
    return " · ".join(shown) if shown else node.op.split("@", 1)[0].rsplit(".", 1)[-1]


class _Side:
    """One definition of one revision: nodes by key, wiring by key, edges as (src, dst) with node keys."""

    def __init__(self, definition: Definition | None) -> None:
        self.nodes: dict[str, Node] = {_key(n): n for n in (definition.nodes if definition else [])}
        by_id = {n.id: _key(n) for n in self.nodes.values()}

        def endpoint(text: str) -> str:
            node, _, port = text.partition(":")
            if node.startswith(GRAPH_PORT_PREFIX):
                return text
            return f"{by_id.get(node, node)}:{port}"

        self.edges = [(endpoint(e.src), endpoint(e.dst)) for e in (definition.edges if definition else [])]
        self.sources: dict[str, dict[str, list[str]]] = {}  # node key -> input port -> source endpoints
        for src, dst in self.edges:
            node, _, port = dst.partition(":")
            self.sources.setdefault(node, {}).setdefault(port, []).append(src)

    def source_text(self, endpoint: str) -> str:
        node, _, port = endpoint.partition(":")
        if node.startswith(GRAPH_PORT_PREFIX):
            return f"input {port}" if node == "$in" else endpoint
        found = self.nodes.get(node)
        return node_label(found) if found is not None else node


def _node_changes(key: str, before: Node, after: Node, old: _Side, new: _Side) -> list[dict[str, Any]]:
    base: dict[str, Any] = {"kind": "changed", "node_uid": key, "node_id": after.id, "label": node_label(after)}
    changes = []
    if before.id != after.id:
        changes.append({**base, "setting": "id", "before": before.id, "after": after.id})
    for field in SEMANTIC_FIELDS:
        a, b = getattr(before, field), getattr(after, field)
        if a != b:
            changes.append({**base, "setting": field, "before": a, "after": b})
    for name in dict.fromkeys([*before.params, *after.params]):
        a, b = before.params.get(name), after.params.get(name)
        if a != b:
            changes.append(
                {
                    **base,
                    "setting": name,
                    "before": None if name not in before.params else _text(a),
                    "after": None if name not in after.params else _text(b),
                }
            )
    old_in, new_in = old.sources.get(key, {}), new.sources.get(key, {})
    ports = list(dict.fromkeys([*old_in, *new_in]))
    for port in ports:
        a_src, b_src = sorted(old_in.get(port, [])), sorted(new_in.get(port, []))
        if a_src != b_src:
            changes.append(
                {
                    **base,
                    "setting": "input" if len(ports) == 1 else f"input {port}",
                    "before": ", ".join(old.source_text(s) for s in a_src) or None,
                    "after": ", ".join(new.source_text(s) for s in b_src) or None,
                }
            )
    return changes


def _size(package: ModelPackage) -> dict[str, Any]:
    analysis = analyze(package)
    summary = report(analysis)["summary"] if analysis.definition is not None else {}
    return {
        "parameters": sum(analysis.param_counts.values()),
        "training_bytes": summary.get("training_bytes_estimate"),
        "batch": summary.get("batch_example"),
        "nodes": sum(len(d.nodes) for d in package.definitions.values()),
    }


def diff_packages(base: ModelPackage, head: ModelPackage) -> dict[str, Any]:
    """``{nodes, edges, changes, counts, size}`` of the GraphDiff contract (revisions are added by the caller)."""
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    changes: list[dict[str, Any]] = []
    for name in dict.fromkeys([*base.definitions, *head.definitions]):
        old, new = _Side(base.definitions.get(name)), _Side(head.definitions.get(name))
        for key in dict.fromkeys([*new.nodes, *old.nodes]):
            before, after = old.nodes.get(key), new.nodes.get(key)
            shown = after or before
            if shown is None:
                continue
            if before is None:
                status = "added"
                changes.append(
                    {
                        "kind": "added",
                        "node_uid": key,
                        "node_id": shown.id,
                        "label": node_label(shown),
                        "setting": None,
                        "before": None,
                        "after": _detail(shown),
                    }
                )
            elif after is None:
                status = "removed"
                changes.append(
                    {
                        "kind": "removed",
                        "node_uid": key,
                        "node_id": shown.id,
                        "label": node_label(shown),
                        "setting": None,
                        "before": _detail(shown),
                        "after": None,
                    }
                )
            else:
                found = _node_changes(key, before, after, old, new)
                changes.extend(found)
                status = "changed" if found else "unchanged"
            nodes.append(
                {
                    "uid": key,
                    "id": shown.id,
                    "label": node_label(shown),
                    "detail": _detail(shown),
                    "definition": name,
                    "status": status,
                    "position": None,
                }
            )
        old_edges, new_edges = set(old.edges), set(new.edges)
        for src, dst in dict.fromkeys([*new.edges, *old.edges]):
            state = (
                "unchanged"
                if (src, dst) in old_edges and (src, dst) in new_edges
                else ("added" if (src, dst) in new_edges else "removed")
            )
            edges.append({"src": src, "dst": dst, "status": state})
    counted = Counter(n["status"] for n in nodes)
    before_size, after_size = _size(base), _size(head)
    same_batch = before_size["batch"] == after_size["batch"]
    return {
        "nodes": nodes,
        "edges": edges,
        "changes": changes,
        "counts": {status: counted.get(status, 0) for status in NODE_STATUSES},
        "size": {
            "parameters_before": before_size["parameters"],
            "parameters_after": after_size["parameters"],
            # Estimates at different example batches are not comparable, so neither is shown.
            "training_bytes_before": before_size["training_bytes"] if same_batch else None,
            "training_bytes_after": after_size["training_bytes"] if same_batch else None,
            "batch_example": after_size["batch"] if same_batch else None,
            "nodes_before": before_size["nodes"],
            "nodes_after": after_size["nodes"],
        },
    }
