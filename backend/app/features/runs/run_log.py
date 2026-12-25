"""
Run log: what a run's sandbox printed, so the owner can watch the assistant
work and see why a run went wrong without opening Fly. The sandbox sends it a
few lines at a time while the run works (sandbox/bin/studio-log, keys blanked
there); only the newest LOG_KEPT characters are kept.

Only the owner reads it: it holds whatever the assistant's tools returned.
What the assistant says itself is its status, plans and summary, not this.
Used by runs/routes.py, runs/service.py (when each run last logged) and
runs/run_removal.py.
"""

from datetime import datetime, timezone

from sqlmodel import Session, col, select

from app.features.runs.models import RunLog

LOG_KEPT = 100_000


def append_to_log(db: Session, run_id: str, text: str) -> None:
    log = db.get(RunLog, run_id) or RunLog(run_id=run_id)
    whole = log.text + text
    if len(whole) > LOG_KEPT:
        # Start at a whole line, so the oldest one shown isn't cut in half.
        whole = whole[-LOG_KEPT:].partition("\n")[2] or whole[-LOG_KEPT:]
        log.trimmed = True
    log.text = whole
    log.updated_at = datetime.now(timezone.utc)
    db.add(log)
    db.commit()


def read_log(db: Session, run_id: str) -> RunLog:
    """The run's log; an empty one when its sandbox never sent anything."""
    return db.get(RunLog, run_id) or RunLog(run_id=run_id, updated_at=None)


def last_logged(db: Session, run_ids: list[str]) -> dict[str, datetime]:
    """When each run's sandbox last sent something, in one query (runs with no log are left out)."""
    query = select(RunLog.run_id, RunLog.updated_at).where(col(RunLog.run_id).in_(run_ids))
    return dict(db.exec(query).all())


def delete_log(db: Session, run_id: str) -> None:
    """Delete a run's log, with the run. Not committed."""
    log = db.get(RunLog, run_id)
    if log is not None:
        db.delete(log)
