"""d16 §3 / ISS-0004: lineage edges between step inputs and outputs, queried up and down across runs."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.core.pipeline_engine.run_store import RunStore, step_lineage


def _url(path: Path) -> str:
    return f"sqlite+aiosqlite:///{path}"


def _step(node_id: str, type_: str, inputs: dict[str, str], outputs: dict[str, str], **extra: Any) -> dict[str, Any]:
    return {
        "node_id": node_id,
        "name": node_id.title(),
        "type": type_,
        "status": extra.pop("status", "completed"),
        "resolved_inputs": inputs,
        "outputs": outputs,
        **extra,
    }


def _run(execution_id: str, steps: list[dict[str, Any]], project_id: str = "default") -> dict[str, Any]:
    return {
        "execution_id": execution_id,
        "pipeline_name": f"pipe-{execution_id}",
        "status": "completed",
        "started_at": "2026-12-18T10:00:00+00:00",
        "project_id": project_id,
        "steps": steps,
    }


TRAIN_RUN = [
    _step("prep", "data_processing", {"config.input_path": "/d/raw"}, {"output_path": "/d/clean"}),
    _step(
        "train",
        "model_training",
        {"dataset_config.dataset_path": "/d/clean", "config.tokenizer_path": "/t/tok"},
        {"model_path": "/m/1", "checkpoint": "/m/1/ckpt"},
    ),
]
SERVE_RUN = [
    _step("opt", "optimization", {"config.input_model_path": "/m/1"}, {"model_path": "/m/1-int8"}),
    _step("deploy", "model_deployment", {"config.model_path": "/m/1-int8"}, {"endpoint": "http://localhost:9001"}),
    _step("eval", "model_evaluation", {"config.model_path": "/m/1-int8"}, {"report_path": "/r/1"}, status="failed"),
]


def test_step_lineage_relations_and_skips() -> None:
    edges = step_lineage(TRAIN_RUN[1])
    assert ("data", "/d/clean", "model", "/m/1", "trained_on") in edges
    assert ("tokenizer", "/t/tok", "model", "/m/1", "derived_from") in edges
    assert all(dst != "/m/1/ckpt" for *_, dst, _r in edges)  # checkpoints are not lineage nodes
    assert step_lineage(SERVE_RUN[1]) == [("model", "/m/1-int8", "endpoint", "http://localhost:9001", "deployed_from")]
    tok = _step("tok", "tokenization", {"config.dataset_path": "/d/clean"}, {"output_path": "/t/tok"})
    assert step_lineage(tok) == [("data", "/d/clean", "tokenizer", "/t/tok", "derived_from")]
    graph = _step("g", "model_graph", {}, {"model_graph": "/g/pkg"}, settings={"model_graph": "abc"})
    assert step_lineage(graph) == [("graph", "graph:abc", "model_graph", "/g/pkg", "derived_from")]


@pytest.mark.asyncio
async def test_lineage_walks_up_and_down_across_runs(tmp_path: Path) -> None:
    store = RunStore(_url(tmp_path / "runs.db"))
    await store.start()
    await store.save(_run("a", TRAIN_RUN))
    await store.save(_run("b", SERVE_RUN))

    up = await store.lineage("http://localhost:9001", direction="up")
    assert {(e["src"], e["dst"]) for e in up["edges"]} == {
        ("/m/1-int8", "http://localhost:9001"),
        ("/m/1", "/m/1-int8"),
        ("/d/clean", "/m/1"),
        ("/t/tok", "/m/1"),
        ("/d/raw", "/d/clean"),
    }
    deployed = next(e for e in up["edges"] if e["dst"] == "http://localhost:9001")
    assert deployed["relation"] == "deployed_from" and deployed["relation_label"] == "deployed from"
    assert deployed["step_name"] == "Deploy" and deployed["pipeline_name"] == "pipe-b"

    down = await store.lineage("/d/clean", direction="down")
    assert {e["dst"] for e in down["edges"]} == {"/m/1", "/m/1-int8", "http://localhost:9001"}  # failed eval: no edge

    one_hop = await store.lineage("/m/1", depth=1)
    assert {(e["src"], e["dst"]) for e in one_hop["edges"]} == {
        ("/d/clean", "/m/1"),
        ("/t/tok", "/m/1"),
        ("/m/1", "/m/1-int8"),
    }
    kinds = {n["uri"]: n["kind"] for n in one_hop["nodes"]}
    assert kinds["/m/1"] == "model" and kinds["/t/tok"] == "tokenizer"

    assert (await store.lineage("/nowhere"))["edges"] == []
    await store.delete("b")
    assert {e["dst"] for e in (await store.lineage("/d/clean", direction="down"))["edges"]} == {"/m/1"}
    await store.close()


@pytest.mark.asyncio
async def test_lineage_stays_inside_the_project(tmp_path: Path) -> None:
    store = RunStore(_url(tmp_path / "runs.db"))
    await store.start()
    await store.save(_run("a", TRAIN_RUN, project_id="vision"))
    await store.save(_run("b", SERVE_RUN, project_id="default"))
    in_default = await store.lineage("http://localhost:9001", project_id="default", direction="up")
    assert {e["src"] for e in in_default["edges"]} == {"/m/1-int8", "/m/1"}  # the training run is another project's
    assert len((await store.lineage("/m/1", project_id="vision", direction="up"))["edges"]) == 3
    await store.close()


@pytest.mark.asyncio
async def test_migration_backfills_lineage_for_runs_already_stored(tmp_path: Path) -> None:
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine

    from backend.core.pipeline_engine.run_store import MIGRATIONS

    db = tmp_path / "runs.db"
    store = RunStore(_url(db))
    await store.start()
    await store.save(_run("a", TRAIN_RUN))
    await store.close()
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    engine = create_engine(f"sqlite:///{db}")
    with engine.begin() as conn:  # back to before lineage, then forward again: edges come from the snapshot
        config.attributes["connection"] = conn
        command.downgrade(config, "0004")
        command.upgrade(config, "head")
    engine.dispose()
    with sqlite3.connect(db) as conn:
        assert conn.execute("select count(*) from lineage_edges").fetchone()[0] == 3


def test_lineage_route_is_scoped_to_the_current_project(monkeypatch: pytest.MonkeyPatch) -> None:
    from backend.api.routes import pipeline as routes
    from backend.dependencies.controller import get_pipeline_controller

    calls: list[tuple[str, str | None, str, int]] = []

    class _Orchestrator:
        async def lineage(self, uri: str, project_id: str | None, direction: str, depth: int) -> dict[str, Any]:
            calls.append((uri, project_id, direction, depth))
            return {"uri": uri, "nodes": [], "edges": []}

    class _Controller:
        orchestrator = _Orchestrator()

    app = FastAPI()
    app.include_router(routes.router)
    app.dependency_overrides[get_pipeline_controller] = lambda: _Controller()
    monkeypatch.setattr(routes, "current_project", lambda request: "vision")
    client = TestClient(app)
    assert client.get("/pipelines/lineage", params={"uri": "/m/1", "direction": "up", "depth": 3}).status_code == 200
    assert calls == [("/m/1", "vision", "up", 3)]
    assert client.get("/pipelines/lineage", params={"uri": "/m/1", "direction": "sideways"}).status_code == 422


@pytest.mark.asyncio
async def test_lineage_nodes_have_labels_and_details_and_edges_carry_the_run(tmp_path: Path) -> None:
    """The Lineage screen's cards: a name, the producing step's summary (or where a source lives), the run's number."""
    store = RunStore(_url(tmp_path / "runs.db"))
    await store.start()
    prep = _step("prep", "data_processing", {"config.input_path": "s3://raw/upload set 2"}, {"output_path": "/d/clean@v3"})
    train = _step(
        "train", "model_training", {"dataset_config.dataset_path": "/d/clean@v3"}, {"model_path": "/m/clf v3"},
        summary="int8 · 11.2 MB",
    )
    data_run = {**_run("r-data", [prep, _step("x", "data_processing", {}, {})]), "run_number": 4}
    train_run = {**_run("r-train", [train]), "run_number": 11, "ended_at": "2026-12-18T11:12:00+00:00"}
    await store.save(data_run)
    await store.save(train_run)
    graph = await store.lineage("/m/clf v3")
    nodes = {n["uri"]: (n["label"], n["detail"]) for n in graph["nodes"]}
    assert nodes == {
        "/m/clf v3": ("clf v3", "int8 · 11.2 MB"),
        "/d/clean@v3": ("clean@v3", "/d"),  # its step has no summary: where it lives
        "s3://raw/upload set 2": ("upload set 2", "s3://raw"),
    }
    runs = {e["execution_id"]: (e["run_number"], e["run_steps"], e["run_ended_at"]) for e in graph["edges"]}
    assert {e["execution_id"]: e["pipeline_kind"] for e in graph["edges"]} == {"r-data": "data", "r-train": "model"}
    assert runs == {"r-data": (4, 2, None), "r-train": (11, 1, "2026-12-18T11:12:00+00:00")}
    await store.close()
