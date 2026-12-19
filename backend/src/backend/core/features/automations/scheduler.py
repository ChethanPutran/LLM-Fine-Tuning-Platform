"""The automation scheduler: a loop started in the API lifespan that checks every enabled automation's trigger and
finishes runs whose pipeline run ended. Each pass is a few database reads; file work (dataset counts and checks)
runs in worker threads inside the platform, so the event loop is not blocked."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime

from sqlalchemy.exc import SQLAlchemyError

from backend.core.features.automations.engine import Engine

logger = logging.getLogger(__name__)

TICK_SECONDS = 60


async def tick(engine: Engine, now: datetime | None = None) -> int:
    """One pass: fire due automations and advance running ones; returns how many fired."""
    now = now or datetime.now(UTC)
    fired = 0
    for run in await engine.store.running():
        try:
            await engine.advance(run)
        except (LookupError, ValueError, RuntimeError, OSError) as exc:
            logger.warning("Automation run %s could not be advanced: %s", run["id"], exc)
    for automation in await engine.store.list_automations(enabled_only=True):
        try:
            firing = await engine.check(automation, now)
            await engine.store.mark(automation["id"], now, firing is not None)
            if firing is not None:
                await engine.fire(automation, firing)
                fired += 1
        except (LookupError, ValueError, RuntimeError, OSError) as exc:
            logger.warning("Automation %s could not be checked: %s", automation["id"], exc)
    return fired


async def run_scheduler(engine: Engine, interval: float = TICK_SECONDS) -> None:
    """Tick until cancelled (lifespan shutdown)."""
    logger.info("Automation scheduler started (every %ss)", interval)
    while True:
        try:
            await tick(engine)
        except SQLAlchemyError as exc:
            logger.error("Automation scheduler pass failed: %s", exc)
        await asyncio.sleep(interval)
