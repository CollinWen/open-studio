"""
Run removal: deleting a run from the record, and deciding what happens to
what it did.

A run's own record (its plans, changes and log) always goes with it. What it
added to the studio is the owner's to choose: keep it (its entries and
comments stay where they are, no longer tied to a run), or delete it too
(the entries it added, with their comments and links, and the comments it
wrote). A run still working is finished first: its token stops working and
a sandbox the studio started is stopped.

Used by runs/routes.py. Kept apart from runs/service.py, which issues and
describes runs.
"""

from sqlmodel import Session

from app.features.comments import service as comments_service
from app.features.entries import service as entries_service
from app.features.runs import launcher, run_log, run_notes
from app.features.runs.models import Run


def delete_run(db: Session, run: Run, with_what_it_added: bool) -> None:
    """Delete the run and its record; with_what_it_added deletes its entries and comments too,
    otherwise they're kept and unlinked from it."""
    if run.finished_at is None:
        # Reads which machine to stop now, before the run is gone.
        launcher.stop_sandbox(run.id)
    if with_what_it_added:
        comments_service.delete_run_comments(db, run.id)
        db.flush()
        entries_service.delete_run_entries(db, run.id)
    else:
        comments_service.unlink_run_comments(db, run.id)
        entries_service.unlink_run_entries(db, run.id)
    run_notes.delete_run_notes(db, run.id)
    run_log.delete_log(db, run.id)
    db.delete(run)
    db.commit()
