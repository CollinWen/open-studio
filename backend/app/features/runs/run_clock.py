"""
Run clock: once a minute, while the backend is awake, fires the schedule
triggers that have come due (trigger_firing.py) and stops the sandboxes of
runs that ran out without finishing (launcher.py), so nothing the studio
started keeps going past its token.

Started with the app (main.py) unless RUN_CLOCK is false (tests). The
backend must stay awake for schedules to fire on time: on Fly, keep one
machine running (min_machines_running = 1 in backend/fly.toml).
"""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from sqlmodel import Session

from app.config import settings
from app.database import engine
from app.features.runs import launcher, service as runs_service
from app.features.runs import trigger_firing

log = logging.getLogger(__name__)

TICK_SECONDS = 60


@asynccontextmanager
async def run_clock() -> AsyncIterator[None]:
    task = asyncio.create_task(_keep_time()) if settings.run_clock else None
    try:
        yield
    finally:
        if task is not None:
            task.cancel()


def tick(now: datetime) -> None:
    """One minute's work."""
    with Session(engine) as db:
        trigger_firing.fire_due_schedules(db, now)
        for run in runs_service.list_runs_to_stop(db):
            launcher.stop_sandbox(run.id)


async def _keep_time() -> None:
    while True:
        try:
            await asyncio.to_thread(tick, datetime.now(timezone.utc))
        except Exception:  # A bad minute must not stop the clock.
            log.exception("The run clock's tick failed")
        await asyncio.sleep(TICK_SECONDS)
