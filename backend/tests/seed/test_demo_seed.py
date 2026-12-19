"""The demo seed fills the real stores through their own APIs, only once, and cleans up after a failure."""

from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient

from backend.core.tenancy.identity.store import get_identity_store
from backend.main import app
from backend.seed import project, runner


def _project_id() -> str:
    async def find() -> str:
        identity = get_identity_store()
        found = await project.existing_project(identity, await project.demo_user(identity))
        assert found is not None
        return str(found["id"])

    return asyncio.run(find())


@pytest.fixture(scope="module")
def seeded() -> runner.SeedReport:
    return asyncio.run(runner.seed_demo())


def test_the_first_run_makes_the_demo_project(seeded: runner.SeedReport) -> None:
    assert not seeded.already_seeded
    assert seeded.created["projects"] == 1
    assert seeded.created["sweep_trials"] == 18
    assert seeded.created["annotations"] == 8


def test_a_second_run_changes_nothing(seeded: runner.SeedReport) -> None:
    again = asyncio.run(runner.seed_demo())
    assert again.already_seeded and again.project_id == seeded.project_id and not again.created


def test_the_api_serves_the_seeded_records(seeded: runner.SeedReport) -> None:
    client = TestClient(app)
    headers = {"X-Project-Id": seeded.project_id}

    def get(path: str) -> list[dict[str, object]]:
        response = client.get(f"/api/v1{path}", headers=headers)
        assert response.status_code == 200, path
        body = response.json()
        return body["items"] if isinstance(body, dict) else body

    sweeps = get("/sweeps")
    assert [(s["status"], s["trials_completed"], s["trials_pruned"]) for s in sweeps] == [("stopped", 10, 5)]
    assert len(get(f"/sweeps/{sweeps[0]['id']}/trials")) == 18
    assert [t["name"] for t in get("/labeling-tasks")] == ["shapes.zip labels"]
    assert [a["enabled"] for a in get("/automations")] == [False]  # disabled: the scheduler never fires it
    assert [c["provider_id"] for c in get("/data-sources/connections")] == ["local"]
    assert len(get("/recipes")) == 1 and len(get("/datasets")) == 1 and len(get("/pipelines/definitions")) == 1


def test_the_sweep_is_not_picked_up_by_the_runner(seeded: runner.SeedReport) -> None:
    from backend.core.features.sweeps import get_sweep_store

    assert asyncio.run(get_sweep_store().unfinished()) == []  # stopped, so no runner drives it
