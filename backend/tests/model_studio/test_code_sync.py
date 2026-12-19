"""Code sync (ISS-0125): edited generated code read back into graph changes; unknown code becomes custom nodes."""

from __future__ import annotations

from typing import Any

import pytest

from backend.core.engines.model_studio.code_sync import CodeSyncConflictError, CodeSyncError, sync
from backend.core.engines.model_studio.codegen import generate
from backend.core.engines.model_studio.mgir import ModelPackage, content_hash
from backend.core.engines.model_studio.templates import TEMPLATES, get_template
from backend.core.engines.model_studio.validator import analyze


def _code(package: dict[str, Any]) -> tuple[str, str]:
    p = ModelPackage.model_validate(package)
    return generate(analyze(p))["files"]["model.py"], content_hash(p)


@pytest.mark.parametrize("template_id", [t["id"] for t in TEMPLATES])
def test_unchanged_code_of_every_template_is_in_sync(template_id: str) -> None:
    package = get_template(template_id)["package"]
    source, digest = _code(package)
    result = sync(package, None, {"model.py": source + "\n# a comment\n"}, digest)
    assert result["in_sync"] and result["changes"] == [] and result["custom_nodes"] == []


def test_edited_parameters_and_a_new_layer_become_graph_changes() -> None:
    package = get_template("mlp_regressor")["package"]
    source, digest = _code(package)
    edited = (
        source.replace("nn.Linear(64, 1)", "nn.Linear(64, 3)")
        .replace("nn.Dropout(p=0.1)", "nn.Dropout(p=0.3)")
        .replace("self.head = nn.Linear(64, 3)", "self.head = nn.Linear(64, 3)\n        self.extra = nn.Tanh()")
        .replace("head = self.head(act2)", "extra = self.extra(act2)\n        head = self.head(extra)")
    )
    result = sync(package, None, {"model.py": edited}, digest)
    changes = {(c["node_id"], c["kind"], c["setting"]) for c in result["changes"]}
    assert ("drop", "changed", "p") in changes
    assert ("head", "changed", "out_features") in changes
    assert ("extra", "added", None) in changes
    assert ("head", "changed", "input") in changes
    assert result["custom_nodes"] == [] and result["report"]["valid"]
    nodes = {n["id"]: n for n in result["package"]["definitions"]["Model"]["nodes"]}
    assert nodes["extra"]["op"] == "core.act.Tanh@1" and nodes["head"]["params"]["out_features"] == 3


def test_code_without_a_component_becomes_a_wired_custom_node() -> None:
    package = get_template("mlp_regressor")["package"]
    source, digest = _code(package)
    edited = source.replace(
        "act2 = self.act2(fc2)", "act2 = fc2\n        for _ in range(2):\n            act2 = act2 * 2"
    )
    result = sync(package, None, {"model.py": edited}, digest)
    [region] = result["custom_nodes"]
    assert region["reason"] == "a loop cannot be shown as graph nodes" and region["inputs"] == ["act2"]
    assert region["start_line"] < region["end_line"]
    nodes = {n["id"]: n for n in result["package"]["definitions"]["Model"]["nodes"]}
    custom = nodes[region["node_id"]]
    assert custom["op"] == "core.external.Module@1" and custom["x-external"]["kind"] == "code"
    edges = result["package"]["definitions"]["Model"]["edges"]
    assert {"src": "fc2:out", "dst": f"{region['node_id']}:x"} in edges
    assert {"src": f"{region['node_id']}:out", "dst": "head:x"} in edges
    assert "act2" not in nodes  # the ReLU is gone
    assert result["report"]["valid"]


def test_stale_hash_syntax_errors_and_changed_inputs_are_refused() -> None:
    package = get_template("mlp_regressor")["package"]
    source, digest = _code(package)
    with pytest.raises(CodeSyncConflictError):
        sync(package, None, {"model.py": source}, "sha256:old")
    with pytest.raises(CodeSyncError, match="line"):
        sync(package, None, {"model.py": source + "\ndef broken(:\n"}, digest)
    with pytest.raises(CodeSyncError, match="forward takes"):
        sync(package, None, {"model.py": source.replace("def forward(self, x:", "def forward(self, z:")}, digest)
    with pytest.raises(CodeSyncError, match=r"model\.py"):
        sync(package, None, {"other.py": source}, digest)
