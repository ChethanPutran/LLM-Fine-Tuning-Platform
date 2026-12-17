"""MGIR → readable PyTorch (d12 §3-4), one-way for the MVP.

Generation is deterministic: nodes are emitted in the validator's topological order (ties broken by the order of the
definition's node list), every node becomes a member named after its id and a local variable of the same name, and
the header carries the content hash and the generator version but no timestamp.

Deviation from d12 for slice 1: code is emitted from string templates and checked with ``ast.parse`` instead of being
built with libcst and run through ruff (ISS-0035). Parameter values are inlined as literals.
"""

from __future__ import annotations

import ast
import re
from typing import Any

from backend.core.model_studio.config import GENERATOR_VERSION
from backend.core.model_studio.mgir import content_hash
from backend.core.model_studio.validator import GRAPH_IN, Analysis, Endpoint


class CodegenError(ValueError):
    """The graph has errors, so no code can be generated."""


def class_name(name: str) -> str:
    parts = [p for p in re.split(r"[^0-9A-Za-z]+", name) if p]
    candidate = "".join(p[:1].upper() + p[1:] for p in parts) or "Model"
    return candidate if candidate[0].isalpha() else f"Model{candidate}"


def _var(a: Analysis, ep: Endpoint) -> str:
    if ep.node == GRAPH_IN:
        return ep.port
    comp = a.components[ep.node]
    return ep.node if len(comp.outputs) == 1 else f"{ep.node}_{ep.port}"


def generate(a: Analysis) -> dict[str, Any]:
    """Return ``{"files": {"model.py": source}, "class_name", "content_hash", "code_map"}``."""
    if a.errors or a.definition is None:
        raise CodegenError(f"The graph has {len(a.errors)} error(s); fix them before generating code")
    definition = a.definition
    cls = class_name(a.package.name)
    digest = content_hash(a.package)
    lines = [
        f'"""Generated from MGIR package "{a.package.name}" ({digest[:19]}…, generator {GENERATOR_VERSION}).',
        "",
        "Edit the graph in Model Studio and regenerate; edits to this file are not synced back yet.",
        '"""',
        "",
        "import torch",
        "from torch import nn",
        "",
        "",
        f"class {cls}(nn.Module):",
    ]
    doc = definition.doc.strip().replace('"""', "'''")
    if doc:
        lines.append(f'    """{doc}"""')
        lines.append("")
    lines += ["    def __init__(self) -> None:", "        super().__init__()"]
    code_map: dict[str, dict[str, int]] = {}
    has_member = False
    for node in a.order:
        comp = a.components[node.id]
        if comp.member is None:
            continue
        code_map[node.id] = {"init_line": len(lines) + 1}
        lines.append(f"        self.{node.id} = {comp.member(a.params[node.id])}")
        has_member = True
    if not has_member:
        lines.append("        # No layers with parameters: forward uses tensor operations only.")

    args = ", ".join(f"{p.name}: torch.Tensor" for p in definition.inputs)
    returns = (
        "torch.Tensor"
        if len(definition.outputs) == 1
        else ("tuple[" + ", ".join("torch.Tensor" for _ in definition.outputs) + "]")
    )
    lines += ["", f"    def forward(self, {args}) -> {returns}:"]
    for node in a.order:
        comp = a.components[node.id]
        sources = a.inputs_of.get(node.id, {})
        ins = {port.name: _var(a, sources[port.name]) for port in comp.inputs}
        call = comp.call(a.params[node.id], ins, f"self.{node.id}") if comp.call else ""
        if len(comp.outputs) == 1:
            target = node.id
        else:
            names = [f"{node.id}_{p}" if (node.id, p) in a.used_outputs else "_" for p in comp.outputs]
            target = _unpack(comp.id, names)
        code_map.setdefault(node.id, {})["forward_line"] = len(lines) + 1
        lines.append(f"        {target} = {call}")
    results = [_var(a, a.output_sources[p.name]) for p in definition.outputs]
    lines.append(f"        return {', '.join(results)}")
    lines += [
        "",
        "",
        "def build_model() -> nn.Module:",
        f'    """Build the "{a.package.name}" model."""',
        f"    return {cls}()",
        "",
    ]
    source = "\n".join(lines)
    try:
        ast.parse(source)
    except SyntaxError as exc:  # a template bug, not a user error
        raise CodegenError(f"Generated code is not valid Python (line {exc.lineno}): {exc.msg}") from exc
    return {
        "files": {"model.py": source},
        "class_name": cls,
        "content_hash": digest,
        "generator_version": GENERATOR_VERSION,
        "code_map": code_map,
    }


def _unpack(component_id: str, names: list[str]) -> str:
    """LSTM returns (out, (h_n, c_n)); GRU and RNN return (out, h_n)."""
    if component_id == "core.nn.LSTM":
        return f"{names[0]}, ({names[1]}, {names[2]})"
    return ", ".join(names)
