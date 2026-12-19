"""Training recipes (d21 "TrainingRecipe"): saved settings with revisions, the editor form, and Run."""

from __future__ import annotations

import io
from collections.abc import Awaitable, Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI, Request, Response
from fastapi.testclient import TestClient

from backend.api.routes import datasets as dataset_routes
from backend.api.routes import recipes as recipe_routes
from backend.controllers import recipe_controller
from backend.controllers.dataset_controller import DatasetController
from backend.core.datasets.store import DatasetStore
from backend.core.training.recipes import RecipeStore
from backend.dependencies import controller as controller_deps

EXECUTION = "11111111-2222-3333-4444-555555555555"


class RecordingOrchestrator:
    """Records the pipelines it is asked to run."""

    def __init__(self) -> None:
        self.pipelines: list[tuple[Any, str]] = []

    async def _execute_pipeline(
        self, pipeline: Any, user_id: Any, priority: Any, project_id: str, pipeline_id: str | None = None
    ) -> dict[str, Any]:
        self.pipelines.append((pipeline, project_id))
        return {"execution_id": EXECUTION, "pipeline_id": pipeline.id, "status": "started"}


@pytest.fixture
def orchestrator(monkeypatch: pytest.MonkeyPatch) -> RecordingOrchestrator:
    fake = RecordingOrchestrator()
    monkeypatch.setattr(controller_deps, "get_orchestrator", lambda: fake)
    return fake


@pytest.fixture
def client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, orchestrator: RecordingOrchestrator
) -> Iterator[TestClient]:
    monkeypatch.setattr(
        recipe_controller, "_controller", recipe_controller.RecipeController(RecipeStore(tmp_path / "r"))
    )
    monkeypatch.setattr(dataset_routes, "_controller", DatasetController(DatasetStore(tmp_path / "uploads", 2**20)))
    app = FastAPI()

    @app.middleware("http")
    async def project_header(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        request.state.project_id = request.headers.get("X-Project-Id") or "default"
        return await call_next(request)

    app.include_router(dataset_routes.router, prefix="/api/v1")
    app.include_router(recipe_routes.router, prefix="/api/v1")
    with TestClient(app) as test_client:
        yield test_client


def _dataset(client: TestClient, project: str = "default") -> str:
    upload = client.post(
        "/api/v1/datasets/upload",
        files={"file": ("corpus.jsonl", io.BytesIO(b'{"text": "a"}\n'), "application/json")},
        headers={"X-Project-Id": project},
    )
    return str(upload.json()["id"])


def _create(client: TestClient, **body: Any) -> Any:
    return client.post("/api/v1/recipes", json={"name": "small gpt", **body})


def test_a_recipe_is_saved_with_revisions_yaml_and_its_dataset(client: TestClient) -> None:
    dataset_id = _dataset(client)
    created = _create(client, settings={"learning_rate": 0.001, "num_epochs": 2}, dataset_id=dataset_id)
    assert created.status_code == 201
    recipe = created.json()
    assert recipe["revision"] == 1 and recipe["dataset_name"] == "corpus.jsonl" and recipe["dataset_version"] == "v1"
    assert "learning_rate: 0.001" in recipe["yaml"] and recipe["edits_since_last_run"] == 1
    path = f"/api/v1/recipes/{recipe['id']}"

    same = client.put(path, json={"name": "renamed", "dataset_id": dataset_id}).json()
    assert same["revision"] == 1 and same["name"] == "renamed" and same["settings"] == recipe["settings"]
    edited = client.put(path, json={"name": "renamed", "dataset_id": dataset_id, "yaml": "learning_rate: 0.002\n"})
    assert edited.json()["revision"] == 2 and edited.json()["settings"] == {"learning_rate": 0.002}
    assert edited.json()["sha256"] != recipe["sha256"]
    assert [r["id"] for r in client.get("/api/v1/recipes").json()] == [recipe["id"]]


def test_bad_settings_yaml_and_bindings_are_refused(client: TestClient) -> None:
    assert _create(client, settings={"no_such_setting": 1}).status_code == 400
    assert _create(client, settings={"learning_rate": "fast"}).status_code == 400
    assert _create(client, yaml="- a list").status_code == 400
    assert _create(client, settings={}, yaml="seed: 1").status_code == 400
    assert _create(client, dataset_id="0123456789ab").status_code == 400
    other = _dataset(client, project="p_other")
    assert _create(client, dataset_id=other).status_code == 400
    assert _create(client, model_graph_id="mg_000000000000").status_code == 400


def test_recipes_stay_in_their_project(client: TestClient) -> None:
    recipe = _create(client).json()
    other = {"X-Project-Id": "p_other"}
    assert client.get(f"/api/v1/recipes/{recipe['id']}", headers=other).status_code == 404
    assert client.get("/api/v1/recipes", headers=other).json() == []
    assert client.put(f"/api/v1/recipes/{recipe['id']}", json={"name": "x"}, headers=other).status_code == 404
    assert client.get("/api/v1/recipes/rc_nothere12345").status_code == 404


def test_the_form_has_the_catalog_fields_that_apply_to_the_model_family(client: TestClient) -> None:
    lm = _create(client, settings={"model_type": "gpt"}).json()
    keys = {f["key"] for s in client.get(f"/api/v1/recipes/{lm['id']}/form").json() for f in s["fields"]}
    assert {"learning_rate", "optimizer", "mixed_precision", "n_layer"} <= keys
    assert not keys & {"dataset_path", "model_graph", "model_name", "validation_split"}
    graph = _create(client, settings={"model_type": "graph"}).json()
    form = client.get(f"/api/v1/recipes/{graph['id']}/form").json()
    keys = {f["key"] for s in form for f in s["fields"]}
    assert "validation_split" in keys and "mixed_precision" not in keys
    optimizer = next(f for s in form for f in s["fields"] if f["key"] == "optimizer")
    assert optimizer["control"] == "select" and {o["value"] for o in optimizer["options"]} >= {"adamw", "sgd"}


def test_run_starts_a_training_pipeline_and_records_the_run(
    client: TestClient, orchestrator: RecordingOrchestrator
) -> None:
    unbound = _create(client).json()
    assert client.post(f"/api/v1/recipes/{unbound['id']}/run", json={"evaluate": True}).status_code == 400
    dataset_id = _dataset(client)
    recipe = _create(client, settings={"num_epochs": 2}, dataset_id=dataset_id, model_name="distilgpt2").json()
    path = f"/api/v1/recipes/{recipe['id']}"
    targeted = client.post(f"{path}/run", json={"evaluate": False, "compute_target_id": "gpu-box"})
    assert targeted.status_code == 400

    started = client.post(f"{path}/run", json={"evaluate": True})
    assert started.status_code == 202 and started.json() == {"execution_id": EXECUTION}
    pipeline, project = orchestrator.pipelines[-1]
    assert project == "default" and set(pipeline.nodes) == {"train", "evaluate"}
    train = pipeline.nodes["train"].config.parameters
    assert (
        train["num_epochs"] == 2
        and train["model_name"] == "distilgpt2"
        and train["dataset_path"].endswith("corpus.jsonl")
    )
    after = client.get(path).json()
    assert after["last_execution_id"] == EXECUTION and after["edits_since_last_run"] == 0
    origin = recipe_controller.get_recipe_controller().store.origin_of(EXECUTION, "default")
    assert origin == {"kind": "recipe", "recipe_id": recipe["id"]}
    assert recipe_controller.get_recipe_controller().store.origin_of(EXECUTION, "p_other") is None
