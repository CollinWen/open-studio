"""
Comment endpoints (the owner and assistants; visitors see no comments):

  GET    /api/comments          comments, newest first. Narrow with ?entry= (one
                                entry's thread, oldest first), ?assistant=, ?run=,
                                ?board=, ?kind=, ?open=true (questions nobody has
                                answered), ?mentioning=<assistant or owner> (comments
                                addressed to it: its inbox) and ?q= (words in the
                                text); ?before=
                                <created_at> for the next page; ?limit= for
                                fewer than a page
  GET    /api/comments/waiting-count  how many questions wait on an answer, all
                                of them {count} (owner only: the studio's count)
  POST   /api/comments          comment on an entry, or reply to a comment
                                {entry_id, kind, text, reply_to}; @names in the
                                text address teammates
  POST   /api/comments/question ask a question that needs an entry of its own
                                {board, question, details}: it becomes a note entry
                                with the question as its first comment (assistants)
  DELETE /api/comments/{id}     take a comment down, with its replies (owner only)

Assistants usually comment through the assistant server (assistant_server/comment_tools.py).
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.auth.owner_auth import require_owner
from app.auth.viewer import Viewer, current_viewer
from app.database import get_db
from app.features.comments import service
from app.features.comments.schemas import CommentCreate, CommentKind, CommentOut, QuestionCreate, WaitingCount

router = APIRouter(prefix="/comments", tags=["comments"])


@router.get("", response_model=list[CommentOut])
def list_comments(
    entry: str | None = None,
    assistant: str | None = None,
    run: str | None = None,
    board: str | None = None,
    kind: CommentKind | None = None,
    open: bool = False,
    q: str | None = None,
    mentioning: str | None = None,
    before: datetime | None = None,
    limit: int = Query(service.PAGE_SIZE, ge=1, le=service.PAGE_SIZE),
    db: Session = Depends(get_db),
    viewer: Viewer = Depends(current_viewer),
):
    try:
        filters = service.CommentFilters(
            entry_id=entry, assistant=assistant, run_id=run, board=board, kind=kind, open_only=open, words=q,
            mentioning=mentioning, before=before, limit=limit,
        )
        return service.list_comments(db, viewer, filters)
    except service.CommentNotAllowedError as error:
        raise HTTPException(status_code=401, detail=str(error))


@router.get("/waiting-count", response_model=WaitingCount, dependencies=[Depends(require_owner)])
def count_waiting(db: Session = Depends(get_db)):
    """How many questions wait on an answer (the studio's comments count)."""
    return WaitingCount(count=service.count_open_questions(db))


@router.post("", response_model=CommentOut)
def add_comment(data: CommentCreate, db: Session = Depends(get_db), viewer: Viewer = Depends(current_viewer)):
    with _refusals():
        return service.add_comment(db, viewer, data)


@router.post("/question", response_model=CommentOut)
def ask_question(data: QuestionCreate, db: Session = Depends(get_db), viewer: Viewer = Depends(current_viewer)):
    with _refusals():
        return service.ask_question(db, viewer, data)


@router.delete("/{comment_id}", status_code=204, dependencies=[Depends(require_owner)])
def delete_comment(comment_id: str, db: Session = Depends(get_db)):
    if not service.delete_comment(db, comment_id):
        raise HTTPException(status_code=404, detail="Comment not found")


@contextmanager
def _refusals() -> Iterator[None]:
    """Turn the service's refusals into HTTP errors."""
    try:
        yield
    except service.CommentNotAllowedError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except service.CommentLimitError as error:
        raise HTTPException(status_code=429, detail=str(error))
