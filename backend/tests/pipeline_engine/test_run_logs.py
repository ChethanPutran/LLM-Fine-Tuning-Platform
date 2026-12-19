"""The Logs screen's endpoints (d21 "Logs") and the step filter of the old logs route (ISS-0061)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
import pytest_asyncio

from backend.core.pipeline.engine.run_store import RunStore, log_level


@pytest_asyncio.fixture
async def store(tmp_path: Path) -> AsyncIterator[RunStore]:
    s = RunStore(f"sqlite+aiosqlite:///{tmp_path / 'runs.db'}")
    await s.start()
    yield s
    await s.close()


async def _fill(store: RunStore, run: str) -> None:
    await store.append_log(run, "Pipeline started")
    for i in range(10):
        await store.append_log(run, f"epoch {i} val_acc 0.{i}", node_id="train")
    await store.append_log(run, "slow batch 100%_done", level="WARNING", node_id="train")
    await store.append_log(run, "tokenizer saved", level="success", node_id="tok")
    await store.append_log(run, "out of memory", level="error", node_id="train")


def test_stored_levels_map_onto_the_four_screen_levels() -> None:
    assert [log_level(x) for x in ("INFO", "success", "warn", "CRITICAL", "debug", "odd")] == [
        "info",
        "info",
        "warning",
        "error",
        "debug",
        "info",
    ]


@pytest.mark.asyncio
async def test_entries_page_forward_and_back_and_filter(store: RunStore) -> None:
    run = str(uuid4())
    await _fill(store, run)
    first = await store.log_entries(run, limit=5)
    assert first["total"] == 14 and len(first["items"]) == 5
    assert first["has_more_after"] and not first["has_more_before"]
    assert first["items"][0]["message"] == "Pipeline started" and first["items"][0]["node_id"] is None

    nxt = await store.log_entries(run, after=first["items"][-1]["line"], limit=5)
    assert nxt["items"][0]["line"] > first["items"][-1]["line"] and nxt["has_more_before"]
    back = await store.log_entries(run, before=nxt["items"][0]["line"], limit=5)
    assert [e["line"] for e in back["items"]] == [e["line"] for e in first["items"]]

    train = await store.log_entries(run, node_id="train", levels=["warning", "error"])
    assert [(e["level"], e["message"]) for e in train["items"]] == [
        ("warning", "slow batch 100%_done"),
        ("error", "out of memory"),
    ]
    assert train["total"] == 2


@pytest.mark.asyncio
async def test_around_centres_the_page_on_a_line(store: RunStore) -> None:
    run = str(uuid4())
    await _fill(store, run)
    lines, truncated = await store.log_search(run, "VAL_ACC 0.5")
    assert len(lines) == 1 and not truncated
    page = await store.log_entries(run, around=lines[0], limit=4)
    assert [e["line"] for e in page["items"]].index(lines[0]) == 2


@pytest.mark.asyncio
async def test_search_treats_wildcards_as_text_and_caps(store: RunStore) -> None:
    run = str(uuid4())
    await _fill(store, run)
    assert len((await store.log_search(run, "100%_d"))[0]) == 1
    assert (await store.log_search(run, "%"))[0] == (await store.log_search(run, "100%"))[0]
    capped, truncated = await store.log_search(run, "epoch", cap=3)
    assert len(capped) == 3 and truncated


@pytest.mark.asyncio
async def test_summary_counts_lines_warnings_and_errors_per_step(store: RunStore) -> None:
    run = str(uuid4())
    await _fill(store, run)
    assert await store.log_summary(run) == [
        {"node_id": None, "lines": 1, "warnings": 0, "errors": 0},
        {"node_id": "train", "lines": 12, "warnings": 1, "errors": 1},
        {"node_id": "tok", "lines": 1, "warnings": 0, "errors": 0},
    ]


@pytest.mark.asyncio
async def test_old_logs_route_filters_by_step(store: RunStore) -> None:
    """ISS-0061: node_id used to be ignored."""
    from backend.core.pipeline.engine.orchestrator import PipelineOrchestrator

    run = uuid4()
    await _fill(store, str(run))

    class LiveLogs:
        async def get_logs(self, execution_id: Any) -> list[str]:
            return ["t - [info] Pipeline started", "t - [info] [train] epoch 0", "t - [info] [tok] saved"]

    orchestrator = PipelineOrchestrator.__new__(PipelineOrchestrator)
    vars(orchestrator)["state_manager"] = LiveLogs()  # a stand-in with only get_logs
    orchestrator.run_store = None
    assert await orchestrator.get_execution_logs(run, node_id="tok") == ["t - [info] [tok] saved"]
    assert len(await orchestrator.get_execution_logs(run) or []) == 3

    orchestrator.run_store = store
    stored = await orchestrator.get_execution_logs(run, node_id="tok")
    assert stored is not None and len(stored) == 1 and stored[0].endswith("[success] [tok] tokenizer saved")
