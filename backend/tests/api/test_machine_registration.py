"""Machine registration (d21 "Compute", ISS-0083): a one-time join token, the worker command, and the redeem on the
worker's first heartbeat."""

from __future__ import annotations

import asyncio
import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient

from backend.core.pipeline.compute import join
from backend.core.pipeline.compute.registration_store import (
    RegistrationStore,
    get_registration_store,
    reset_registration_store,
)
from backend.core.pipeline.engine.orchestration.models import WorkerHeartbeat
from backend.core.pipeline.engine.orchestration.shared_memory import SharedMemoryStore
from backend.core.pipeline.engine.orchestration.worker import SharedMemoryWorker
from backend.core.platform.config import settings
from backend.core.tenancy.audit.store import reset_audit_store
from backend.core.tenancy.identity import store as identity
from backend.main import app

TOKEN = re.compile(r"MW_JOIN_TOKEN=(mwj_\S+)")


class FakeRedis:
    """The heartbeats and shared values the join protocol reads and writes."""

    def __init__(self) -> None:
        self.heartbeats: list[WorkerHeartbeat] = []
        self.values: dict[tuple[str, str], Any] = {}

    async def list_worker_heartbeats(self) -> list[WorkerHeartbeat]:
        return self.heartbeats

    async def get_shared_value(self, namespace: str, key: str) -> Any | None:
        return self.values.get((namespace, key))

    async def set_shared_value(self, namespace: str, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        self.values[(namespace, key)] = value

    def beat(self, machine_id: str, token: str) -> None:
        self.heartbeats.append(
            WorkerHeartbeat(
                worker_id=f"w-{machine_id}",
                machine_id=machine_id,
                last_seen=datetime.now(UTC),
                metadata={join.HEARTBEAT_KEY: join.token_hash(token)},
            )
        )


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    asyncio.run(identity.reset_identity_store())
    asyncio.run(reset_audit_store())
    asyncio.run(reset_registration_store())
    for name, value in (
        ("RUN_STORE_URL", f"sqlite+aiosqlite:///{tmp_path / 'runs.db'}"),
        ("API_TOKENS", ""),
        ("OIDC_ISSUER", ""),
        ("ORCHESTRATION_BACKEND", "shared_memory"),
        ("REDIS_URL", "redis://:s3cret@10.0.4.2:6379/0"),
    ):
        monkeypatch.setattr(settings, name, value)
    yield TestClient(app)
    asyncio.run(identity.reset_identity_store())
    asyncio.run(reset_audit_store())
    asyncio.run(reset_registration_store())


def _register(client: TestClient) -> tuple[dict[str, Any], str]:
    created = client.post("/api/v1/compute/machines/registrations")
    assert created.status_code == 201, created.text
    body = created.json()
    found = TOKEN.search(body["command"])
    assert found is not None
    return body, found.group(1)


def test_registration_returns_a_command_with_a_one_time_token_and_masks_the_redis_password(client: TestClient) -> None:
    body, token = _register(client)
    assert "s3cret" not in body["command"] and "REDIS_URL=redis://***@10.0.4.2:6379/0" in body["command"]
    assert body["command"].endswith("python -m backend.core.pipeline.engine.orchestration.runner pipeline-worker")
    assert "password is hidden" in body["instructions"]
    expires = datetime.fromisoformat(body["token_expires_at"])
    assert timedelta(minutes=59) < expires - datetime.now(UTC) <= timedelta(minutes=60)
    assert _register(client)[1] != token
    events = client.get("/api/v1/audit/events", params={"action": "machine_registered"}).json()["items"]
    assert len(events) == 2 and events[0]["resource_id"].startswith("mr_")


def test_registration_needs_shared_workers(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "ORCHESTRATION_BACKEND", "local")
    refused = client.post("/api/v1/compute/machines/registrations")
    assert refused.status_code == 409 and "shared_memory" in refused.json()["detail"]


def test_the_first_heartbeat_redeems_the_token_once(client: TestClient) -> None:
    _, token = _register(client)
    redis = FakeRedis()
    redis.beat("lab-3", token)
    store = get_registration_store()

    async def scenario() -> None:
        assert await join.redeem_pending(redis, store) == 1
        await join.wait_for_verdict(redis, join.token_hash(token), wait_seconds=0)
        assert await join.redeem_pending(redis, store) == 0  # answered already
        assert await store.registered_machines() == {"lab-3"}
        # Another machine with the same token is refused; the same machine again (a restart) is accepted.
        assert await store.redeem(join.token_hash(token), "lab-4") == "join token was already used by another machine"
        assert await store.redeem(join.token_hash(token), "lab-3") is None
        await store.close()

    asyncio.run(scenario())


def test_unknown_and_expired_tokens_are_refused(tmp_path: Path) -> None:
    async def scenario() -> None:
        store = RegistrationStore(f"sqlite+aiosqlite:///{tmp_path / 'runs.db'}")
        await store.add("mr_old", join.token_hash("mwj_old"), "admin", datetime.now(UTC) - timedelta(minutes=1))
        redis = FakeRedis()
        redis.beat("lab-5", "mwj_old")
        redis.beat("lab-6", "mwj_never_issued")
        assert await join.redeem_pending(redis, store) == 2
        with pytest.raises(join.JoinRefusedError, match="expired"):
            await join.wait_for_verdict(redis, join.token_hash("mwj_old"), wait_seconds=0)
        with pytest.raises(join.JoinRefusedError, match="unknown join token"):
            await join.wait_for_verdict(redis, join.token_hash("mwj_never_issued"), wait_seconds=0)
        with pytest.raises(join.JoinRefusedError, match="No answer"):
            await join.wait_for_verdict(redis, join.token_hash("mwj_nobody_asked"), wait_seconds=0)
        await store.close()

    asyncio.run(scenario())


def test_a_worker_with_a_token_sends_its_hash_in_the_heartbeat_not_the_token() -> None:
    written: list[WorkerHeartbeat] = []

    class Store:
        consumer_group = "g"

        async def write_heartbeat(self, heartbeat: WorkerHeartbeat) -> None:
            written.append(heartbeat)
            worker._running = False

    worker = SharedMemoryWorker(
        store=cast(SharedMemoryStore, Store()),
        worker_id="w1",
        machine_id="lab-7",
        heartbeat_interval_seconds=0,
        join_token="mwj_secret",
    )
    worker._running = True
    asyncio.run(worker._heartbeat_loop())
    [beat] = written
    assert beat.metadata[join.HEARTBEAT_KEY] == join.token_hash("mwj_secret")
    assert "mwj_secret" not in beat.model_dump_json()
