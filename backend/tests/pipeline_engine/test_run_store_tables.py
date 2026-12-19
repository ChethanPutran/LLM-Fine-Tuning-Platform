"""ISS-0004: Alembic-managed run store with step, metric, log and artifact tables."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from backend.core.pipeline.engine.run_store import RunStore
from backend.core.platform.database.base import MIGRATIONS


def _head() -> str | None:
    """The newest Alembic revision of the run store (so the test follows new revisions)."""
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    return ScriptDirectory.from_config(config).get_current_head()


def _url(path: Path) -> str:
    return f"sqlite+aiosqlite:///{path}"


def _snapshot(execution_id: str, series: list[dict[str, float]], status: str = "running") -> dict[str, Any]:
    return {
        "execution_id": execution_id,
        "pipeline_name": "tables",
        "status": status,
        "started_at": "2026-12-18T10:00:00+00:00",
        "steps": [
            {
                "node_id": "prep",
                "name": "Preprocessing",
                "type": "data_processing",
                "status": "completed",
                "progress": 100,
                "outputs": {"output_path": "/var/data/processed/1"},
                "metric_series": [],
            },
            {
                "node_id": "train",
                "name": "Training",
                "type": "model_training",
                "status": status,
                "progress": 40.0,
                "summary": None,
                "outputs": {"model_path": "/var/models/training/1", "routes": "ignored"},
                "metric_series": series,
            },
        ],
    }


def _tables(db: Path) -> set[str]:
    with sqlite3.connect(db) as conn:
        return {r[0] for r in conn.execute("select name from sqlite_master where type='table'")}


def _head() -> str:
    """The newest Alembic revision (each branch adds its own, so the test does not name one)."""
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    from backend.core.platform.database.base import MIGRATIONS

    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    return str(ScriptDirectory.from_config(config).get_current_head())


@pytest.mark.asyncio
async def test_a_store_made_before_migrations_is_stamped_and_upgraded(tmp_path: Path) -> None:
    db = tmp_path / "runs.db"
    with sqlite3.connect(db) as conn:  # the table create_all() made before Alembic
        conn.execute(
            "create table pipeline_runs (execution_id varchar(64) primary key, pipeline_name varchar(255) not null, "
            "status varchar(32) not null, started_at datetime, ended_at datetime, error text, snapshot json not null, "
            "updated_at datetime not null)"
        )
        conn.execute(
            "insert into pipeline_runs values ('old', 'p', 'completed', '2026-12-17 10:00:00', null, null, "
            '\'{"execution_id": "old", "pipeline_name": "p"}\', \'2026-12-17 10:00:00\')'
        )
    store = RunStore(_url(db))
    await store.start()
    assert {"alembic_version", "pipeline_steps", "step_metrics", "step_logs", "run_artifacts", "users", "api_tokens", "projects", "project_members", "lineage_edges", "jobs", "registered_models", "model_versions"} <= _tables(db)
    with sqlite3.connect(db) as conn:
        assert conn.execute("select version_num from alembic_version").fetchone()[0] == _head()
    assert [r["execution_id"] for r in await store.list(5)] == ["old"]
    await store.close()
    with sqlite3.connect(db) as conn:  # a run saved by the old code: snapshot only
        conn.execute(
            "insert into pipeline_runs (execution_id, pipeline_name, status, started_at, ended_at, error, snapshot, "
            "updated_at) values ('older', 'p', 'completed', '2026-12-16 10:00:00', null, null, ?, "
            "'2026-12-16 10:00:00')",
            (
                '{"execution_id": "older", "steps": [{"node_id": "t", "name": "Training", "type": "model_training", '
                '"status": "completed", "outputs": {"model_path": "/m"}}]}',
            ),
        )
    again = RunStore(_url(db))  # a second start is a no-op upgrade, and fills the step tables
    await again.start()
    assert [a["uri"] for a in await again.artifacts("model_path")] == ["/m"]
    await again.close()


@pytest.mark.asyncio
async def test_steps_metrics_artifacts_and_logs_are_queryable(tmp_path: Path) -> None:
    store = RunStore(_url(tmp_path / "runs.db"))
    await store.start()
    run = str(uuid4())
    await store.save(_snapshot(run, [{"step": 1, "train_loss": 2.0}]))
    await store.save(
        _snapshot(
            run, [{"step": 1, "train_loss": 2.0}, {"step": 2, "train_loss": 1.5, "val_loss": 1.7}], status="completed"
        )
    )
    assert await store.metrics(run) == {"train": {"train_loss": [[1.0, 2.0], [2.0, 1.5]], "val_loss": [[2.0, 1.7]]}}
    assert await store.metrics(run, "prep") == {}

    models = await store.artifacts("model_path")
    assert [(a["uri"], a["step_name"], a["step_status"]) for a in models] == [
        ("/var/models/training/1", "Training", "completed")
    ]
    assert {a["kind"] for a in await store.artifacts()} == {"model_path", "output_path"}  # "routes" is not one

    await store.append_log(run, "Step started", node_id="train")
    await store.append_log(run, "Run finished", level="success")
    lines = await store.logs(run)
    assert lines[0].endswith("[info] [train] Step started") and lines[1].endswith("[success] Run finished")
    assert len(await store.logs(run, node_id="train")) == 1

    assert await store.delete(run)
    assert await store.metrics(run) == {} and await store.logs(run) == [] and await store.artifacts() == []
    await store.close()


@pytest.mark.asyncio
async def test_migrations_downgrade_to_base_and_back(tmp_path: Path) -> None:
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine

    from backend.core.platform.database.base import MIGRATIONS

    db = tmp_path / "runs.db"
    store = RunStore(_url(db))
    await store.start()
    await store.close()
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    engine = create_engine(f"sqlite:///{db}")
    with engine.begin() as conn:
        config.attributes["connection"] = conn
        command.downgrade(config, "base")
    assert _tables(db) == {"alembic_version"}
    with engine.begin() as conn:
        config.attributes["connection"] = conn
        command.upgrade(config, "head")
    assert "run_artifacts" in _tables(db)
    engine.dispose()


@pytest.mark.asyncio
async def test_logs_come_from_the_store_when_the_live_copy_is_gone(tmp_path: Path) -> None:
    from backend.core.pipeline.engine.orchestrator import PipelineOrchestrator

    store = RunStore(_url(tmp_path / "runs.db"))
    await store.start()
    run = uuid4()
    await store.append_log(str(run), "Training started", node_id="train")

    class NoLiveLogs:
        async def get_logs(self, execution_id: Any) -> None:
            return None

    orchestrator = PipelineOrchestrator.__new__(PipelineOrchestrator)
    orchestrator.run_store = store
    orchestrator.state_manager = NoLiveLogs()  # type: ignore[assignment]
    logs = await orchestrator.get_execution_logs(run)
    assert logs is not None and logs[0].endswith("[info] [train] Training started")
    await store.close()
