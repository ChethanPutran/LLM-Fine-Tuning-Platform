"""Subgraph instances: a node whose op names another definition (d09 §4)."""

from __future__ import annotations

import types
from typing import Any

import pytest
import torch

from backend.core.engines.model_studio.codegen import generate
from backend.core.engines.model_studio.dryrun import dry_run
from backend.core.engines.model_studio.mgir import ModelPackage
from backend.core.engines.model_studio.validator import analyze, report


def _block() -> dict[str, Any]:
    return {
        "doc": "Conv-BN-ReLU with a residual connection.",
        "params": [{"name": "channels", "type": "int", "default": 16}],
        "inputs": [{"name": "x", "type": {"dtype": "float32", "shape": ["B", 16, "H", "W"]}}],
        "outputs": [{"name": "y"}],
        "nodes": [
            {
                "id": "conv",
                "op": "core.nn.Conv2d@1",
                "params": {"in_channels": "=channels", "out_channels": "=channels", "kernel_size": 3, "padding": 1},
            },
            {"id": "bn", "op": "core.nn.BatchNorm2d@1", "params": {"num_features": "=channels"}},
            {"id": "add", "op": "core.math.add@1", "params": {}},
            {"id": "act", "op": "core.act.ReLU@1", "params": {}},
        ],
        "edges": [
            {"src": "$in:x", "dst": "conv:x"},
            {"src": "conv:out", "dst": "bn:x"},
            {"src": "bn:out", "dst": "add:a"},
            {"src": "$in:x", "dst": "add:b"},
            {"src": "add:out", "dst": "act:x"},
            {"src": "act:out", "dst": "$out:y"},
        ],
    }


def _package(second_channels: int = 16) -> dict[str, Any]:
    return {
        "name": "res_net",
        "symbols": {"B": {"example": 2}, "H": {"example": 8}, "W": {"example": 8}},
        "definitions": {
            "Model": {
                "inputs": [{"name": "img", "type": {"dtype": "float32", "shape": ["B", 3, "H", "W"]}}],
                "outputs": [{"name": "logits"}],
                "nodes": [
                    {
                        "id": "stem",
                        "op": "core.nn.Conv2d@1",
                        "params": {"in_channels": 3, "out_channels": 16, "kernel_size": 3, "padding": 1},
                    },
                    {"id": "block1", "op": "Block", "params": {}},
                    {
                        "id": "widen",
                        "op": "core.nn.Conv2d@1",
                        "params": {"in_channels": 16, "out_channels": second_channels, "kernel_size": 1},
                    },
                    {"id": "block2", "op": "Block", "params": {"channels": second_channels}},
                    {"id": "gap", "op": "core.nn.AdaptiveAvgPool2d@1", "params": {"output_size": 1}},
                    {"id": "flat", "op": "core.tensor.Flatten@1", "params": {}},
                    {
                        "id": "head",
                        "op": "core.nn.Linear@1",
                        "params": {"in_features": second_channels, "out_features": 5},
                    },
                ],
                "edges": [
                    {"src": "$in:img", "dst": "stem:x"},
                    {"src": "stem:out", "dst": "block1:x"},
                    {"src": "block1:y", "dst": "widen:x"},
                    {"src": "widen:out", "dst": "block2:x"},
                    {"src": "block2:y", "dst": "gap:x"},
                    {"src": "gap:out", "dst": "flat:x"},
                    {"src": "flat:out", "dst": "head:x"},
                    {"src": "head:out", "dst": "$out:logits"},
                ],
            },
            "Block": _block(),
        },
        "submodels": {"model": {"definition": "Model"}},
    }


def _build(source: str) -> torch.nn.Module:
    module = types.ModuleType("generated")
    exec(compile(source, "<test>", "exec"), module.__dict__)
    return module.build_model()


def test_instances_validate_with_types_and_counts_from_their_body() -> None:
    a = analyze(ModelPackage.model_validate(_package()))
    rep = report(a)
    assert rep["valid"], rep["diagnostics"]
    assert rep["outputs"]["logits"]["shape"] == ["B", "5"]
    assert rep["nodes"]["block1"]["definition"] == "Block"
    block_params = 16 * 16 * 9 + 16 + 2 * 16  # conv + bias + batch-norm affine
    assert rep["nodes"]["block1"]["params"] == block_params
    assert a.subgraphs["block2"].types[("act", "out")].shape[1] == 16


def test_codegen_shares_a_class_per_argument_set_and_matches_pytorch() -> None:
    same = generate(analyze(ModelPackage.model_validate(_package())))["files"]["model.py"]
    assert same.count("class Block(") == 1 and "class Block2(" not in same
    different = analyze(ModelPackage.model_validate(_package(second_channels=24)))
    source = generate(different)["files"]["model.py"]
    assert "class Block(" in source and "class Block2(" in source
    model = _build(source)
    assert sum(p.numel() for p in model.parameters()) == report(different)["summary"]["parameters"]
    assert model(torch.zeros(2, 3, 8, 8)).shape == (2, 5)
    assert dry_run(different)["ok"]


def test_errors_inside_a_subgraph_are_reported_on_the_instance() -> None:
    package = _package(second_channels=24)
    package["definitions"]["Model"]["nodes"][3]["params"] = {}  # Block defaults to 16 channels, receives 24
    rep = report(analyze(ModelPackage.model_validate(package)))
    errors = [d for d in rep["diagnostics"] if d["severity"] == "error"]
    assert errors and errors[0]["code"] == "E-SUBGRAPH-001" and errors[0]["node"] == "block2"
    assert "inside Block" in errors[0]["message"]


def test_recursive_subgraphs_are_rejected() -> None:
    package = _package()
    block = package["definitions"]["Block"]
    block["nodes"].append({"id": "again", "op": "Block", "params": {}})
    block["edges"].append({"src": "act:out", "dst": "again:x"})
    parsed = ModelPackage.model_validate(package)
    on_instance = [d for d in report(analyze(parsed))["diagnostics"] if d.get("node") == "block1"]
    assert on_instance and "cannot be recursive" in on_instance[0]["message"]
    assert "E-STRUCT-010" in {d["code"] for d in report(analyze(parsed, definition="Block"))["diagnostics"]}


def test_a_definition_can_be_checked_on_its_own() -> None:
    package = ModelPackage.model_validate(_package())
    rep = report(analyze(package, definition="Block"))
    assert rep["valid"] and rep["definition"] == "Block"
    assert rep["outputs"]["y"]["shape"] == ["B", "16", "H", "W"]
    assert not report(analyze(package, definition="Missing"))["valid"]


@pytest.mark.parametrize("dtype", ["int64"])
def test_declared_input_dtype_family_is_enforced(dtype: str) -> None:
    package = _package()
    package["definitions"]["Model"]["inputs"][0]["type"]["dtype"] = dtype
    package["definitions"]["Model"]["nodes"][0] = {"id": "stem", "op": "core.tensor.Flatten@1", "params": {}}
    rep = report(analyze(ModelPackage.model_validate(package)))
    assert not rep["valid"]


@pytest.mark.parametrize(
    ("op", "params", "target", "reference"),
    [
        (
            "core.loss.CrossEntropy@1",
            {"label_smoothing": 0.2},
            "classes",
            lambda p, t: torch.nn.functional.cross_entropy(p, t, label_smoothing=0.2),
        ),
        ("core.loss.MSE@1", {}, "same", torch.nn.functional.mse_loss),
        (
            "core.loss.L1@1",
            {"reduction": "sum"},
            "same",
            lambda p, t: torch.nn.functional.l1_loss(p, t, reduction="sum"),
        ),
        ("core.loss.Huber@1", {"delta": 0.5}, "same", lambda p, t: torch.nn.functional.huber_loss(p, t, delta=0.5)),
        ("core.loss.BCEWithLogits@1", {}, "same", torch.nn.functional.binary_cross_entropy_with_logits),
    ],
)
def test_loss_components_match_pytorch(op: str, params: dict[str, Any], target: str, reference: Any) -> None:
    target_type = {"dtype": "int64", "shape": ["B"]} if target == "classes" else {"dtype": "float32", "shape": ["B", 3]}
    package = ModelPackage.model_validate(
        {
            "name": "objective",
            "definitions": {
                "Objective": {
                    "inputs": [
                        {"name": "pred", "type": {"dtype": "float32", "shape": ["B", 3]}},
                        {"name": "target", "type": target_type},
                    ],
                    "outputs": [{"name": "loss"}],
                    "nodes": [{"id": "loss_fn", "op": op, "params": params}],
                    "edges": [
                        {"src": "$in:pred", "dst": "loss_fn:pred"},
                        {"src": "$in:target", "dst": "loss_fn:target"},
                        {"src": "loss_fn:out", "dst": "$out:loss"},
                    ],
                }
            },
            "submodels": {"model": {"definition": "Objective"}},
        }
    )
    a = analyze(package)
    assert report(a)["outputs"]["loss"]["shape"] == []
    module = types.ModuleType("objective")
    exec(compile(generate(a, factory="build_objective")["files"]["model.py"], "<t>", "exec"), module.__dict__)
    pred = torch.randn(4, 3)
    tgt = torch.tensor([0, 2, 1, 2]) if target == "classes" else torch.rand(4, 3)
    assert torch.allclose(module.build_objective()(pred, tgt), reference(pred, tgt))


def test_loss_rejects_mismatched_targets() -> None:
    package = _package()
    package["definitions"]["Model"]["nodes"].append({"id": "mse", "op": "core.loss.MSE@1", "params": {}})
    package["definitions"]["Model"]["edges"] += [
        {"src": "head:out", "dst": "mse:pred"},
        {"src": "flat:out", "dst": "mse:target"},
    ]
    rep = report(analyze(ModelPackage.model_validate(package)))
    assert any(d["code"] == "E-SHAPE-002" and d.get("node") == "mse" for d in rep["diagnostics"])


def test_subgraph_inputs_may_be_untyped() -> None:
    package = _package()
    del package["definitions"]["Block"]["inputs"][0]["type"]
    parsed = ModelPackage.model_validate(package)
    assert report(analyze(parsed))["valid"]
    assert "E-STRUCT-009" in {d["code"] for d in report(analyze(parsed, definition="Block"))["diagnostics"]}
