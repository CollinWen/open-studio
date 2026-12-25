"""
Live runs: whether a run's token should still work, checked on every request
that carries one (by auth/viewer.py), and noting the first time it does, which
moves the run from "starting" to "working", and the last (at most once a
minute), which tells a run still going from one that went quiet.

A run token stops working when it expires (checked in auth/run_tokens.py) or
when its run is finished, by the assistant or the owner (checked here). Kept apart
from service.py so auth can use it without pulling in the rest of the studio.
"""

from datetime import datetime, timedelta, timezone

from sqlmodel import Session

from app.features.runs.models import Run


CALLED_EVERY = timedelta(minutes=1)


def find_live_run(db: Session, run_id: str) -> Run | None:
    run = db.get(Run, run_id)
    if run is None or run.finished_at is not None:
        return None
    now = datetime.now(timezone.utc)
    last = run.last_called_at
    if last is not None and last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)  # SQLite gives times back without a zone
    if run.started_at is None or last is None or now - last >= CALLED_EVERY:
        run.started_at = run.started_at or now
        run.last_called_at = now
        db.add(run)
        db.commit()
        db.refresh(run)
    return run
