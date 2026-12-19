"""Validation passes P4 (backend capability) and P5 (device, precision, memory) against a run target (d09 §11)."""

from __future__ import annotations

import copy
from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.controllers.model_studio_controller import ModelStudioController
from backend.core.engines.model_studio.config import GraphTarget
from backend.core.engines.model_studio.mgir import ModelPackage
from backend.core.engines.model_studio.targets import Host, check_target
from backend.core.engines.model_studio.templates import get_template
from backend.core.engines.model_studio.validator import analyze, report

CPU_HOST = Host(cuda=False, bf16_cuda=False, cuda_memory=None, ram=16 * 2**30)
OLD_GPU_HOST = Host(cuda=True, bf16_cuda=False, cuda_memory=8 * 2**30, ram=16 * 2**30)


def _template(template_id: str) -> ModelPackage:
    template = get_template(template_id)
    assert template is not None
    return ModelPackage.model_validate(copy.deepcopy(template["package"]))


def _codes(package: ModelPackage, target: GraphTarget, host: Host) -> tuple[list[str], dict[str, Any]]:
    a = analyze(package)
    seen = len(a.diagnostics)
    info = check_target(a, target, report(a)["summary"], host)
    return [d.code for d in a.diagnostics[seen:]], info


def _no_linear() -> ModelPackage:
    data = copy.deepcopy(get_template("blank")["package"])  # type: ignore[index]
    data["definitions"]["Model"]["nodes"] = [{"id": "drop", "uid": "drop", "op": "core.nn.Dropout@1", "params": {}}]
    data["definitions"]["Model"]["edges"] = [{"src": "$in:x", "dst": "drop:x"}, {"src": "drop:out", "dst": "$out:y"}]
    data["layout"] = {}
    return ModelPackage.model_validate(data)


def test_the_default_target_adds_nothing_to_a_valid_graph() -> None:
    codes, info = _codes(_template("mlp_regressor"), GraphTarget(), CPU_HOST)
    assert codes == []
    assert info["resolved_device"] == "cpu" and info["device_memory_bytes"] == CPU_HOST.ram
    assert info["training_bytes_estimate"] > 0


def test_onnx_warns_about_symbolic_dims_the_export_fixes() -> None:
    assert _codes(_template("mlp_regressor"), GraphTarget(backend="onnx"), CPU_HOST)[0] == []
    assert _codes(_template("lstm_sequence_classifier"), GraphTarget(backend="onnx"), CPU_HOST)[0] == ["W-BACKEND-101"]


def test_int8_needs_linear_layers_and_a_cpu() -> None:
    assert _codes(_no_linear(), GraphTarget(backend="torch_int8"), CPU_HOST)[0] == ["E-BACKEND-001"]
    assert _codes(_template("transformer_text_classifier"), GraphTarget(backend="torch_int8"), CPU_HOST)[0] == []
    codes, _ = _codes(_template("mlp_regressor"), GraphTarget(backend="torch_int8", device="cuda"), OLD_GPU_HOST)
    assert codes == ["E-DEVICE-002"]


def test_device_and_precision_follow_the_host() -> None:
    mlp = _template("mlp_regressor")
    assert _codes(mlp, GraphTarget(device="cuda"), CPU_HOST)[0] == ["E-DEVICE-001"]
    assert _codes(mlp, GraphTarget(precision="fp16"), CPU_HOST)[0] == ["E-DEVICE-002"]
    assert _codes(mlp, GraphTarget(precision="bf16"), CPU_HOST)[0] == []
    assert _codes(mlp, GraphTarget(precision="bf16"), OLD_GPU_HOST)[0] == ["E-DEVICE-002"]
    codes, info = _codes(mlp, GraphTarget(precision="fp16"), OLD_GPU_HOST)
    assert codes == [] and info["resolved_device"] == "cuda" and info["device_memory_bytes"] == 8 * 2**30


def test_low_precision_lowers_the_estimate_and_memory_is_checked() -> None:
    mlp = _template("mlp_regressor")
    full = _codes(mlp, GraphTarget(), CPU_HOST)[1]["training_bytes_estimate"]
    half = _codes(mlp, GraphTarget(precision="bf16"), CPU_HOST)[1]["training_bytes_estimate"]
    assert 0 < half < full
    tiny = Host(cuda=False, bf16_cuda=False, cuda_memory=None, ram=full)
    assert _codes(mlp, GraphTarget(), tiny)[0] == ["W-MEM-101"]
    assert _codes(mlp, GraphTarget(memory_fraction=1.0), tiny)[0] == []


def test_the_api_takes_a_target_and_serves_its_schema(monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.core.engines.model_studio import targets
    from backend.main import app

    monkeypatch.setattr(targets.Host, "detect", classmethod(lambda cls: CPU_HOST))
    client = TestClient(app)
    schema = client.get("/api/v1/model-studio/components").json()["target"]
    assert schema["properties"]["backend"]["enum"] == ["torch", "onnx", "torch_int8"]
    body = {"package": _template("mlp_regressor").model_dump(mode="json"), "target": {"precision": "fp16"}}
    result = client.post("/api/v1/model-studio/validate", json=body).json()
    assert not result["valid"] and result["counts"]["errors"] == 1
    assert [d["code"] for d in result["diagnostics"]] == ["E-DEVICE-002"]
    assert result["target"]["precision"] == "fp16"
    sub = ModelStudioController._validate_sync(
        _template("mlp_regressor"), False, "Model", GraphTarget(precision="fp16")
    )
    assert "target" not in sub  # a definition checked on its own has no run target


def test_subgraph_instances_are_checked_through_their_nodes() -> None:
    """An instance has no lowering of its own; P4 looks at the nodes inside (and int8 finds a Linear there)."""
    data = copy.deepcopy(get_template("mlp_regressor")["package"])  # type: ignore[index]
    model_name = data["submodels"]["model"]["definition"]
    model = data["definitions"][model_name]
    first_in = next(p["name"] for p in model["inputs"])
    out_edge = next(e for e in model["edges"] if e["dst"].startswith("$out:"))
    data["definitions"]["Block"] = {
        "params": [],
        "inputs": [{"name": "x"}],
        "outputs": [{"name": "y"}],
        "nodes": [
            {"id": "fc", "uid": "fc", "op": "core.nn.Linear@1", "params": {"in_features": 16, "out_features": 4}}
        ],
        "edges": [{"src": "$in:x", "dst": "fc:x"}, {"src": "fc:out", "dst": "$out:y"}],
    }
    model["nodes"] = [{"id": "block", "uid": "block", "op": "Block", "params": {}}]
    model["edges"] = [{"src": f"$in:{first_in}", "dst": "block:x"}, {"src": "block:y", "dst": out_edge["dst"]}]
    data["layout"] = {}
    package = ModelPackage.model_validate(data)
    assert not [d for d in analyze(package).diagnostics if d.severity == "error"]
    codes, _ = _codes(package, GraphTarget(backend="torch"), CPU_HOST)
    assert "E-BACKEND-001" not in codes
    codes, _ = _codes(package, GraphTarget(backend="torch_int8"), CPU_HOST)
    assert "E-BACKEND-001" not in codes
