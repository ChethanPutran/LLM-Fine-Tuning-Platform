"""Standalone project export (d12 §9): the zip installs nothing from the platform, passes its own tests and trains."""

from __future__ import annotations

import copy
import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.core.engines.model_studio.export import export_project, package_name
from backend.core.engines.model_studio.mgir import ModelPackage
from backend.core.engines.model_studio.templates import get_template


def _template(template_id: str, **head: int) -> ModelPackage:
    template = get_template(template_id)
    assert template is not None
    data = copy.deepcopy(template["package"])
    for node in data["definitions"]["Model"]["nodes"]:
        if node["id"] == "head":
            node["params"].update(head)
    return ModelPackage.model_validate(data)


def _extract(data: bytes, root: Path) -> Path:
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        zf.extractall(root)
        top = {n.split("/", 1)[0] for n in zf.namelist()}
    assert len(top) == 1
    return root / top.pop()


def _run(project: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(project / "src")}
    return subprocess.run(
        [sys.executable, *args], cwd=project, env=env, capture_output=True, text=True, timeout=600, check=False
    )


def _no_platform_imports(project: Path) -> None:
    for file in project.rglob("*.py"):
        text = file.read_text()
        assert "from backend" not in text and "import backend" not in text, file


def test_a_table_model_project_passes_its_tests_and_trains(tmp_path: Path) -> None:
    name, data = export_project(_template("mlp_regressor", out_features=2), {"target_column": "label"})
    assert name == "mlp_regressor.zip"
    project = _extract(data, tmp_path)
    _no_platform_imports(project)
    recipe = json.loads((project / "configs" / "recipe.json").read_text())
    assert recipe["input_shape"] == [8, 16] and recipe["output_shape"] == [8, 2] and recipe["target_column"] == "label"

    tests = _run(project, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests")
    assert tests.returncode == 0, tests.stdout + tests.stderr
    assert "3 passed" in tests.stdout

    rng = np.random.default_rng(0)
    x = rng.normal(size=(600, 16)).astype(np.float32)
    frame = pd.DataFrame(x, columns=[f"f{i}" for i in range(16)])
    frame["label"] = np.where(x[:, 0] + x[:, 1] > 0, "yes", "no")
    frame.to_csv(tmp_path / "train.csv", index=False)
    run = _run(
        project,
        "-m",
        "mlp_regressor.train",
        "--data",
        str(tmp_path / "train.csv"),
        "--num-epochs",
        "15",
        "--learning-rate",
        "0.003",
        "--out",
        str(tmp_path / "run"),
    )
    assert run.returncode == 0, run.stderr
    history = json.loads((tmp_path / "run" / "history.json").read_text())
    assert history[-1]["val_accuracy"] > 0.8
    spec = json.loads((tmp_path / "run" / "spec.json").read_text())
    assert spec["classes"] == ["no", "yes"] and len(spec["mean"]) == 16
    assert (tmp_path / "run" / "model.pt").exists()


def test_an_image_model_project_trains_on_a_folder(tmp_path: Path) -> None:
    project = _extract(export_project(_template("small_resnet_cnn", out_features=2))[1], tmp_path / "out")
    size = json.loads((project / "configs" / "recipe.json").read_text())["input_shape"]
    for label, value in (("dark", 30), ("light", 220)):
        folder = tmp_path / "images" / label
        folder.mkdir(parents=True)
        for i in range(6):
            Image.new("RGB", (size[3], size[2]), (value + i, value, value)).save(folder / f"{i}.png")
    run = _run(
        project,
        "-m",
        "small_resnet_cnn.train",
        "--data",
        str(tmp_path / "images"),
        "--num-epochs",
        "2",
        "--out",
        str(tmp_path / "run"),
    )
    assert run.returncode == 0, run.stderr
    assert json.loads((tmp_path / "run" / "spec.json").read_text())["kind"] == "image_folder"


def test_token_models_export_without_a_training_loop(tmp_path: Path) -> None:
    project = _extract(export_project(_template("transformer_text_classifier"))[1], tmp_path)
    assert not (project / "src" / "transformer_text_classifier" / "train.py").exists()
    assert "No training loop is included" in (project / "README.md").read_text()
    tests = _run(project, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests")
    assert tests.returncode == 0, tests.stdout + tests.stderr


def test_package_names_are_python_identifiers() -> None:
    assert package_name("TinyGPT v2") == "tiny_gpt_v2"
    assert package_name("123") == "model_123"
    assert package_name("my_model") == "my_model"


def test_the_export_endpoint_serves_a_zip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.api.routes import model_studio as routes
    from backend.controllers.model_studio_controller import ModelStudioController
    from backend.core.engines.model_studio.store import ModelGraphStore
    from backend.main import app

    controller = ModelStudioController()
    controller.store = ModelGraphStore(tmp_path / "graphs")
    monkeypatch.setattr(routes, "_controller", controller)
    saved = controller.store.create(_template("mlp_regressor"))
    client = TestClient(app)
    response = client.get(f"/api/v1/model-graphs/{saved['id']}/export", params={"task": "regression"})
    assert response.status_code == 200 and response.headers["content-type"] == "application/zip"
    assert 'filename="mlp_regressor.zip"' in response.headers["content-disposition"]
    recipe = json.loads(zipfile.ZipFile(io.BytesIO(response.content)).read("mlp_regressor/configs/recipe.json"))
    assert recipe["task"] == "regression"
    assert client.get("/api/v1/model-graphs/mg_000000000000/export").status_code == 404
    assert client.get(f"/api/v1/model-graphs/{saved['id']}/export", params={"task": "other"}).status_code == 422
