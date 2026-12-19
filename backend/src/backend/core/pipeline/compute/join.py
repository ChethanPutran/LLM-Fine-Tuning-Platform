"""Joining the shared worker queue with a one-time registration token (ISS-0083, d21 "Compute").

Protocol, over the Redis the workers already share:

1. An admin creates a token (``registration.create_registration``); only its hash is stored, in the database.
2. The worker starts with ``MW_JOIN_TOKEN`` and puts the token's hash in its heartbeat (``HEARTBEAT_KEY``). It takes
   no task until it has a verdict.
3. The API's redeemer (``run_redeemer``) sees the hash, redeems it in the database (once, before expiry) and writes
   the verdict to the shared namespace ``compute-join`` under the hash.
4. The worker reads the verdict: accepted, it starts taking tasks and drops the hash from its heartbeat; refused or no
   verdict within ``JOIN_WAIT_SECONDS``, it stops with ``JoinRefusedError``.

The plain token never leaves the worker's environment. This is an onboarding record, not an access control: a process
that has the Redis credentials can still read the task stream (Redis ACLs are the boundary; d17).
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from typing import Any, Protocol

from redis.exceptions import RedisError
from sqlalchemy.exc import SQLAlchemyError

from backend.core.pipeline.compute.registration_store import RegistrationStore, get_registration_store
from backend.core.platform.config import settings

logger = logging.getLogger(__name__)

JOIN_TOKEN_ENV = "MW_JOIN_TOKEN"
HEARTBEAT_KEY = "join_token_sha256"
NAMESPACE = "compute-join"
VERDICT_TTL_SECONDS = 3600
JOIN_WAIT_SECONDS = 120.0
JOIN_POLL_SECONDS = 1.0
REDEEM_EVERY_SECONDS = 2.0


class JoinRefusedError(RuntimeError):
    """The API refused the join token, or did not answer in time."""


class JoinStore(Protocol):
    """The part of ``SharedMemoryStore`` the join protocol uses."""

    async def list_worker_heartbeats(self) -> list[Any]: ...

    async def get_shared_value(self, namespace: str, key: str) -> Any | None: ...

    async def set_shared_value(self, namespace: str, key: str, value: Any, ttl_seconds: int | None = None) -> None: ...


def token_hash(token: str) -> str:
    """The stored form of a join token."""
    return "sha256:" + hashlib.sha256(token.encode()).hexdigest()


async def wait_for_verdict(
    store: JoinStore, hashed: str, wait_seconds: float = JOIN_WAIT_SECONDS, poll_seconds: float = JOIN_POLL_SECONDS
) -> None:
    """Worker side: return once the API accepted the token; raise JoinRefusedError when refused or not answered."""
    deadline = time.monotonic() + wait_seconds
    while True:
        verdict = await store.get_shared_value(NAMESPACE, hashed)
        if isinstance(verdict, dict):
            if verdict.get("accepted"):
                logger.info("Join token accepted; this machine is registered as %s", verdict.get("machine_id"))
                return
            raise JoinRefusedError(f"The API refused this machine's join token: {verdict.get('reason')}")
        if time.monotonic() >= deadline:
            raise JoinRefusedError(
                f"No answer to the join token within {wait_seconds:.0f}s: is the API running with "
                "ORCHESTRATION_BACKEND=shared_memory on the same Redis?"
            )
        await asyncio.sleep(poll_seconds)


async def redeem_pending(store: JoinStore, registrations: RegistrationStore) -> int:
    """API side: redeem the join tokens in worker heartbeats that have no verdict yet; returns how many were decided."""
    decided = 0
    for beat in await store.list_worker_heartbeats():
        hashed = (beat.metadata or {}).get(HEARTBEAT_KEY)
        if not isinstance(hashed, str) or await store.get_shared_value(NAMESPACE, hashed) is not None:
            continue
        reason = await registrations.redeem(hashed, beat.machine_id)
        verdict = {"accepted": reason is None, "reason": reason, "machine_id": beat.machine_id}
        await store.set_shared_value(NAMESPACE, hashed, verdict, ttl_seconds=VERDICT_TTL_SECONDS)
        if reason is None:
            logger.info("Machine %s joined the worker queue with a registration token", beat.machine_id)
        else:
            logger.warning("Refused the join token of machine %s: %s", beat.machine_id, reason)
        decided += 1
    return decided


async def run_redeemer(orchestrator: Any) -> None:
    """Background task of the API in shared-memory mode: answer join tokens every REDEEM_EVERY_SECONDS."""
    if settings.ORCHESTRATION_BACKEND != "shared_memory":
        return
    while True:
        store = getattr(getattr(orchestrator, "node_dispatcher", None), "store", None)
        if store is not None:
            try:
                await redeem_pending(store, get_registration_store())
            except (RedisError, SQLAlchemyError, OSError) as exc:
                logger.error("Could not answer machine join tokens: %s", exc)
        await asyncio.sleep(REDEEM_EVERY_SECONDS)
