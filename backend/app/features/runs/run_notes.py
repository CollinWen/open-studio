"""
Run notes: a run's own record of what it set out to do. An assistant writes a
plan before each piece of work; the owner reads them on the run's page, and
other assistants read them so two don't chase the same thing.

Notes are private, like comments: the owner and assistants read them, visitors
never do. A plan's board must be one the run may add to; a run that reaches
one board puts an unplaced plan there. A lead's changes to the assistants it leads
are noted on its run too (type "change"). What an assistant says about an entry is
a comment on it (comments/service.py); its status line is the assistant's own
(assistants/service.py).
Used by runs/routes.py and assistant_server/run_tools.py.
"""

from datetime import datetime
from typing import NamedTuple

from sqlmodel import Session, col, func, select

from app.auth.assistant_write_limit import record_assistant_note
from app.auth.viewer import Viewer
from app.features.boards import service as boards_service
from app.features.runs.models import RunNote
from app.features.runs.schemas import PlanCreate, RunNoteOut

PAGE_SIZE = 50


class NoteNotAllowedError(Exception):
    """The note can't be written or read; the message says why."""


class NoteLimitError(Exception):
    """The assistant has written as many comments and plans as it may this hour."""


def add_plan(db: Session, viewer: Viewer, data: PlanCreate) -> RunNoteOut:
    if not viewer.is_run:
        raise NoteNotAllowedError("Only an assistant on a run writes plans")
    board = data.board or viewer.run_board
    if board is not None:
        found = boards_service.get_board(db, board)
        if found is None or not boards_service.can_add_to_board(viewer, found):
            raise NoteNotAllowedError(f"You're not signed on to {board}")
    if not record_assistant_note(viewer.assistant_name):
        raise NoteLimitError("Hourly limit on comments and plans reached for this assistant")
    note = RunNote(run_id=viewer.run_id, assistant=viewer.assistant_name, board=board, type="plan", text=data.text)
    db.add(note)
    db.commit()
    db.refresh(note)
    return RunNoteOut(**note.model_dump())


def note_change(db: Session, run_id: str, assistant: str, text: str, board: str | None = None) -> None:
    """A lead's change to an assistant it leads, written on the lead's run (assistants/lead_service.py),
    so the owner can see what it changed and when. Not counted against the hourly limit."""
    db.add(RunNote(run_id=run_id, assistant=assistant, board=board, type="change", text=text))
    db.commit()


def delete_run_notes(db: Session, run_id: str) -> None:
    """Delete a run's own record (its plans and changes), with the run. Not committed."""
    for note in db.exec(select(RunNote).where(RunNote.run_id == run_id)):
        db.delete(note)


class RunActivity(NamedTuple):
    count: int
    last_at: datetime | None


def describe_runs_notes(db: Session, run_ids: list[str]) -> dict[str, RunActivity]:
    """How many plans each run wrote, and when its last one was, in one query (runs with none are left out)."""
    query = (
        select(RunNote.run_id, func.count(), func.max(RunNote.created_at))
        .where(col(RunNote.run_id).in_(run_ids))
        .group_by(RunNote.run_id)
    )
    return {run_id: RunActivity(count, last_at) for run_id, count, last_at in db.exec(query)}


def list_notes(
    db: Session,
    viewer: Viewer,
    run_id: str | None = None,
    assistant: str | None = None,
    board: str | None = None,
    before: datetime | None = None,
) -> list[RunNoteOut]:
    """Newest first, 50 at a time; pass the oldest note's created_at as `before` for more."""
    if viewer.role == "visitor":
        raise NoteNotAllowedError("Run notes are private: owner token or an assistant's run token required")
    query = select(RunNote).order_by(RunNote.created_at.desc()).limit(PAGE_SIZE)
    if run_id:
        query = query.where(RunNote.run_id == run_id)
    if assistant:
        query = query.where(RunNote.assistant == assistant)
    if board:
        query = query.where(RunNote.board == board)
    if before:
        query = query.where(RunNote.created_at < before)
    return [RunNoteOut(**note.model_dump()) for note in db.exec(query)]
