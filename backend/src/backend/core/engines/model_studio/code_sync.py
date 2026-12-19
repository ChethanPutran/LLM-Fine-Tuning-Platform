"""Edited generated code back to graph changes (d12 §6, ISS-0125): the reverse direction of ``codegen``.

The edited ``model.py`` is parsed with ``ast`` (never imported or run). In the class codegen emits for the
definition, ``__init__`` gives the members (``self.<id> = ...``) and ``forward`` the dataflow, one statement per
node. Each statement is matched against the component templates (``code_match``):

- a statement a component reproduces exactly becomes (or stays) that node, with the parameters read from the code
  and edges from the variables it reads;
- anything else (a loop, an expression no component renders, a member built from a class of the file) becomes a
  custom-code region: an opaque ``external`` node (``core/engines/model_studio/external.py``) wired to the variables the
  statement reads, reported in ``custom_nodes``.

The result is the working copy with the changes applied (not saved), the changes as GraphDiff shows them and the
validator report of the new graph.
"""

from __future__ import annotations

import ast
import keyword
import re
from dataclasses import dataclass, field
from typing import Any

from backend.core.engines.model_studio import code_match
from backend.core.engines.model_studio.codegen import CodegenError, generate
from backend.core.engines.model_studio.components import Component
from backend.core.engines.model_studio.diff import diff_packages
from backend.core.engines.model_studio.external import EXTRA_KEY, MAX_INPUTS, component_id, input_ports
from backend.core.engines.model_studio.mgir import RESERVED_IDS, ModelPackage, content_hash
from backend.core.engines.model_studio.validator import SUBGRAPH_CATEGORY, Analysis, analyze, report

MODEL_FILE = "model.py"
GAP = 110
POINT = 2  # a layout position is [x, y]
MAX_ID = 64


class CodeSyncError(ValueError):
    """The edited code cannot be read back; the message says what to change."""


class CodeSyncConflictError(CodeSyncError):
    """The graph changed since the code was generated (``base_content_hash`` is not the working copy's)."""


@dataclass
class _Statement:
    """One forward statement as a node: what it reads, what it writes, and how it maps."""

    node: dict[str, Any]
    outputs: dict[str, str]  # variable -> endpoint
    inputs: dict[str, str] = field(default_factory=dict)  # port -> endpoint it reads
    region: dict[str, Any] | None = None


def _members(init: ast.FunctionDef | None) -> dict[str, ast.Assign]:
    out: dict[str, ast.Assign] = {}
    for stmt in init.body if init else []:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            target = stmt.targets[0]
            if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self":
                out[target.attr] = stmt
    return out


def _method(cls: ast.ClassDef, name: str) -> ast.FunctionDef | None:
    return next((s for s in cls.body if isinstance(s, ast.FunctionDef) and s.name == name), None)


def _self_refs(node: ast.AST) -> list[str]:
    return [
        n.attr
        for n in ast.walk(node)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "self"
    ]


def _target_names(target: ast.expr) -> list[str] | None:
    """Flattened names of an assignment target (``a, (b, c)``); None for anything but names and tuples."""
    if isinstance(target, ast.Name):
        return [target.id]
    if isinstance(target, ast.Tuple):
        out: list[str] = []
        for item in target.elts:
            names = _target_names(item)
            if names is None:
                return None
            out += names
        return out
    return None


def _identifier(text: str, taken: set[str]) -> str:
    base = re.sub(r"[^a-z0-9_]+", "_", text.lower()).strip("_") or "custom"
    base = (f"n_{base}" if base[0].isdigit() else base)[:MAX_ID]
    if keyword.iskeyword(base) or base in RESERVED_IDS:
        base = f"{base[: MAX_ID - 7]}_custom"
    candidate, i = base, 2
    while candidate in taken:
        candidate, i = f"{base[: MAX_ID - 4]}_{i}", i + 1
    taken.add(candidate)
    return candidate


class _Reader:
    def __init__(self, analysis: Analysis, tree: ast.Module, cls: ast.ClassDef, source: str) -> None:
        assert analysis.definition is not None
        self.a = analysis
        self.definition = analysis.definition
        self.source = source
        self.members = _members(_method(cls, "__init__"))
        self.classes = {s.name: s for s in tree.body if isinstance(s, ast.ClassDef)}
        self.existing = {n.id: n for n in self.definition.nodes}
        self.variables: dict[str, str] = {p.name: f"$in:{p.name}" for p in self.definition.inputs}
        self.taken: set[str] = set()
        self.statements: list[_Statement] = []
        self.generated = _generated_members(analysis)

    def component(self, node_id: str) -> Component | None:
        return self.a.components.get(node_id) if node_id in self.existing else None

    def read(self, stmt: ast.stmt) -> None:
        """Map one forward statement to a node, a custom region, or (``y = x``) a new name for a value."""
        if (
            isinstance(stmt, ast.Assign)
            and len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
            and isinstance(stmt.value, ast.Name)
            and stmt.value.id in self.variables
        ):
            self.variables[stmt.targets[0].id] = self.variables[stmt.value.id]
            return
        mapped = self._mapped(stmt)
        self.statements.append(mapped or self._custom(stmt))
        self.variables.update(self.statements[-1].outputs)

    def _mapped(self, stmt: ast.stmt) -> _Statement | None:
        if not isinstance(stmt, ast.Assign) or len(stmt.targets) != 1:
            return None
        names = _target_names(stmt.targets[0])
        if not names:
            return None
        refs = [r for r in _self_refs(stmt.value) if r in self.members]
        node_id = refs[0] if refs else names[0]
        if node_id in self.taken or len(set(refs)) > 1:
            return None
        member_stmt = self.members.get(node_id)
        member = member_stmt.value if member_stmt else None
        current = self.component(node_id)
        old = self.existing.get(node_id)
        if current is not None and current.category == SUBGRAPH_CATEGORY:
            found = self._subgraph(node_id, current, member, stmt.value)
        else:
            found = code_match.find(node_id, member, stmt.value, current, dict(old.params) if old else None)
        if found is None:
            return None
        outputs = found.component.outputs
        if len(names) != len(outputs) and not (len(outputs) == 1 and len(names) == 1):
            return None
        if any(v not in self.variables for v in found.inputs.values()):
            return None
        self.taken.add(node_id)
        node: dict[str, Any] = (
            old.model_dump(mode="json", exclude_none=True) if old else {"id": node_id, "uid": node_id}
        )
        if found.component is not current:
            node.pop("label", None)
        node.update(op=found.component.ref, params=found.params)
        out = {name: f"{node_id}:{port}" for name, port in zip(names, outputs, strict=False) if name != "_"}
        return _Statement(node=node, outputs=out, inputs={p: self.variables[v] for p, v in found.inputs.items()})

    def _subgraph(
        self, node_id: str, component: Component, member: ast.expr | None, call: ast.expr
    ) -> code_match.Match | None:
        """A subgraph instance stays as it is when its member line is unchanged; only its wiring is read."""
        if not code_match.same(member, self.generated.get(node_id)):
            return None
        ports = [p.name for p in component.inputs]
        if not (
            isinstance(call, ast.Call)
            and code_match.same(call.func, code_match.parse_expr(f"self.{node_id}"))
            and not call.keywords
            and len(call.args) == len(ports)
            and all(isinstance(a, ast.Name) for a in call.args)
        ):
            return None
        old = self.existing[node_id]
        names = [a.id for a in call.args if isinstance(a, ast.Name)]
        return code_match.Match(component, dict(old.params), dict(zip(ports, names, strict=True)))

    def _custom(self, stmt: ast.stmt) -> _Statement:
        """A statement no component reproduces: an external node reading the graph variables it uses."""
        written = [n.id for n in ast.walk(stmt) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)]
        reads = [
            n.id
            for n in ast.walk(stmt)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in self.variables
        ]
        reads = list(dict.fromkeys(reads))
        if not written:
            raise CodeSyncError(f"Line {stmt.lineno}: a statement in forward must assign a variable")
        if not reads:
            raise CodeSyncError(f"Line {stmt.lineno}: the statement uses no input or earlier result of the graph")
        if len(reads) > MAX_INPUTS:
            raise CodeSyncError(
                f"Line {stmt.lineno}: custom code may read at most {MAX_INPUTS} graph values, not {len(reads)}"
            )
        refs = [r for r in _self_refs(stmt) if r in self.members]
        name = refs[0] if refs else written[-1]
        node_id = _identifier(name, self.taken | set(self.variables))
        start, end = stmt.lineno, stmt.end_lineno or stmt.lineno
        label = name
        member = self.members.get(name)
        if member is not None and isinstance(member.value, ast.Call) and isinstance(member.value.func, ast.Name):
            cls = self.classes.get(member.value.func.id)
            label = member.value.func.id
            if cls is not None:
                start, end = cls.lineno, cls.end_lineno or cls.lineno
        ports = input_ports(len(reads))
        region = {
            "node_id": node_id,
            "name": label,
            "reason": _reason(stmt),
            "inputs": reads,
            "outputs": [written[-1]],
            "file": MODEL_FILE,
            "start_line": start,
            "end_line": end,
        }
        node = {
            "id": node_id,
            "uid": node_id,
            "op": component_id(len(reads)),
            "params": {"parameters": 0, "out_shape": [], "out_dtype": "float32"},
            "label": f"Custom: {label}"[:60],
            EXTRA_KEY: {
                "kind": "code",
                "file": MODEL_FILE,
                "start_line": start,
                "end_line": end,
                "source": ast.get_source_segment(self.source, stmt) or "",
            },
        }
        inputs = {port: self.variables[name] for port, name in zip(ports, reads, strict=True)}
        return _Statement(node=node, outputs={written[-1]: f"{node_id}:out"}, inputs=inputs, region=region)


def _reason(stmt: ast.stmt) -> str:
    if isinstance(stmt, ast.For | ast.While):
        return "a loop cannot be shown as graph nodes"
    if isinstance(stmt, ast.If):
        return "a data-dependent branch cannot be shown as graph nodes"
    if isinstance(stmt, ast.Assign) and len(stmt.targets) > 1:
        return "a chained assignment cannot be shown as graph nodes"
    return "no library component renders this code"


def _generated_members(analysis: Analysis) -> dict[str, ast.expr]:
    """Member expressions of the generated class, by node id (subgraph instances are compared with these)."""
    try:
        generated = generate(analysis)
    except CodegenError:
        return {}
    tree = ast.parse(generated["files"][MODEL_FILE])
    cls = next(s for s in tree.body if isinstance(s, ast.ClassDef) and s.name == generated["class_name"])
    return {name: stmt.value for name, stmt in _members(_method(cls, "__init__")).items()}


def _layout(package: dict[str, Any], definition: str, node_ids: list[str]) -> None:
    layout = package.setdefault("layout", {}).setdefault(definition, {})
    if not isinstance(layout, dict):
        return
    ys = [p[1] for p in layout.values() if isinstance(p, list) and len(p) == POINT]
    bottom = max(ys, default=0)
    for node_id in node_ids:
        if node_id not in layout:
            bottom += GAP
            layout[node_id] = [0, bottom]


def _report(package: ModelPackage, definition: str | None) -> dict[str, Any]:
    return report(analyze(package, definition=definition))


def sync(package: dict[str, Any], definition: str | None, files: dict[str, str], base_hash: str) -> dict[str, Any]:
    """The CodeSyncResult of edited ``files`` against the working copy ``package`` (nothing is saved)."""
    try:
        current = ModelPackage.model_validate(package)
    except ValueError as exc:
        raise CodeSyncError(f"The working copy is not a valid graph: {exc}") from exc
    if content_hash(current) != base_hash:
        raise CodeSyncConflictError(
            "The graph changed since this code was generated; regenerate the code and apply your edit again"
        )
    analysis = analyze(current, definition=definition)
    if analysis.errors or analysis.definition is None:
        raise CodeSyncError("The graph has errors; fix them in the graph before editing its code")
    source = files.get(MODEL_FILE)
    if source is None:
        raise CodeSyncError(f"Send the edited {MODEL_FILE}; got {', '.join(sorted(files)) or 'no files'}")
    generated = generate(analysis)
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise CodeSyncError(f"{MODEL_FILE} line {exc.lineno}: {exc.msg}") from exc
    if code_match.same(tree, ast.parse(generated["files"][MODEL_FILE])):
        return {
            "in_sync": True,
            "package": package,
            "changes": [],
            "custom_nodes": [],
            "report": _report(current, definition),
        }
    new_package, regions = _apply(analysis, tree, source, generated["class_name"])
    new = ModelPackage.model_validate(new_package)
    changes = diff_packages(current, new)["changes"]
    return {
        "in_sync": not changes,
        "package": new.model_dump(mode="json", exclude_none=True),
        "changes": changes,
        "custom_nodes": regions,
        "report": _report(new, definition),
    }


def _apply(
    analysis: Analysis, tree: ast.Module, source: str, class_name: str
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """The package with the definition rebuilt from the edited class, and the custom-code regions."""
    cls = next((s for s in tree.body if isinstance(s, ast.ClassDef) and s.name == class_name), None)
    if cls is None:
        raise CodeSyncError(f"{MODEL_FILE} has no class {class_name}; keep the generated class name")
    forward = _method(cls, "forward")
    if forward is None:
        raise CodeSyncError(f"{class_name} has no forward method")
    reader = _Reader(analysis, tree, cls, source)
    assert analysis.definition is not None
    args = [a.arg for a in forward.args.args[1:]]
    expected = [p.name for p in analysis.definition.inputs]
    if args != expected:
        raise CodeSyncError(
            f"forward takes ({', '.join(expected)}); rename or add graph inputs in the graph, not in the code"
        )
    body = [s for s in forward.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    if not body or not isinstance(body[-1], ast.Return) or body[-1].value is None:
        raise CodeSyncError("forward must end with a return of the graph outputs")
    for stmt in body[:-1]:
        reader.read(stmt)
    returned = body[-1].value
    items = returned.elts if isinstance(returned, ast.Tuple) else [returned]
    outputs = [p.name for p in analysis.definition.outputs]
    if len(items) != len(outputs) or not all(isinstance(i, ast.Name) and i.id in reader.variables for i in items):
        raise CodeSyncError(f"forward must return the {len(outputs)} graph output(s) as variables of forward")
    nodes = [s.node for s in reader.statements]
    edges = [{"src": src, "dst": f"{s.node['id']}:{port}"} for s in reader.statements for port, src in s.inputs.items()]
    edges += [
        {"src": reader.variables[i.id], "dst": f"$out:{out}"}
        for i, out in zip(items, outputs, strict=True)
        if isinstance(i, ast.Name)
    ]
    package = analysis.package.model_dump(mode="json", exclude_none=True)
    definition = package["definitions"][analysis.definition_name]
    definition["nodes"], definition["edges"] = nodes, edges
    _layout(package, analysis.definition_name, [n["id"] for n in nodes])
    return package, [s.region for s in reader.statements if s.region is not None]
