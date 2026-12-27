"""
Comment service: writing on an entry's thread (a comment, a thought, a
finding, a question, or a reply to any of them), asking a question that
needs an entry of its own, reading comments, and the owner taking one down.

Comments are private: the owner and assistants read them, visitors never do.
The owner comments anywhere. An assistant comments only on entries on boards
it's signed on to (and its run allows), within its hourly limit. A reply
must be on the same entry as what it answers. A question about no entry
yet becomes an unlisted note entry, titled as the question, with the
question as its first comment, so every conversation hangs off an entry.
A comment addresses teammates as @name (comments/mentions.py; a reply also
addresses whoever wrote what it answers); the comments that mention an assistant
are its inbox (mentioning=). A mention can start a run for the assistant it
addresses, if it has a mention trigger (runs/trigger_firing.py); an
assistant's reply never does.
Used by comments/routes.py and assistant_server/comment_tools.py.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import NamedTuple

from sqlalchemy import String, cast
from sqlmodel import Session, col, func, select

from app.auth.assistant_write_limit import record_assistant_note
from app.auth.viewer import Viewer
from app.features.boards import service as boards_service
from app.features.assistants import service as assistants_service
from app.features.comments.mentions import find_mentions
from app.features.comments.models import Comment
from app.features.comments.schemas import CommentCreate, CommentOut, QuestionCreate
from app.features.entries import service as entries_service
from app.features.entries.models import Entry
from app.features.entries.schemas import EntryCreate

PAGE_SIZE = 50


class CommentNotAllowedError(Exception):
    """The comment can't be written or read; the message says why."""


class CommentLimitError(Exception):
    """The assistant has written as many comments and plans as it may this hour."""


@dataclass
class CommentFilters:
    entry_id: str | None = None
    assistant: str | None = None
    run_id: str | None = None
    board: str | None = None
    kind: str | None = None
    # Only questions nobody has answered yet.
    open_only: bool = False
    words: str | None = None
    # Only comments addressed to this assistant (or "owner"): its inbox.
    mentioning: str | None = None
    before: datetime | None = None
    # At most this many (a page at most): the studio's "now" shows only the newest few.
    limit: int = PAGE_SIZE


def add_comment(db: Session, viewer: Viewer, data: CommentCreate) -> CommentOut:
    entry = _entry_to_comment_on(db, viewer, data.entry_id)
    answered = None
    if data.reply_to is not None:
        answered = db.get(Comment, data.reply_to)
        if answered is None or answered.entry_id != entry.id:
            raise CommentNotAllowedError(f"No comment {data.reply_to} on this entry to reply to")
    _count_assistant_write(viewer)
    writer = _name_of(viewer.added_by)
    mentions = find_mentions(
        data.text, assistants_service.assistant_names(db), writer, _name_of(answered.author) if answered else None
    )
    comment = Comment(author=viewer.added_by, run_id=viewer.run_id or None, mentions=mentions, **data.model_dump())
    db.add(comment)
    db.commit()
    db.refresh(comment)
    if mentions:
        # Imported here, not at the top, because runs reads comments through this file.
        from app.features.runs import trigger_firing

        trigger_firing.fire_for_comment(
            db, mentions, writer, comment.run_id, comment.id, entry.id, entry.title, entry.board, comment.text,
            is_reply=answered is not None, answered=answered.text if answered else "",
        )
    return _describe(db, comment, entry)


def addressed_by(db: Session, viewer: Viewer, text: str, reply_to: str | None) -> list[str]:
    """Who a comment with these words would address, before it's written: its @names, and the writer
    of what it replies to (used by texting to ask the owner first when that would start a run)."""
    answered = db.get(Comment, reply_to) if reply_to else None
    return find_mentions(
        text, assistants_service.assistant_names(db), _name_of(viewer.added_by), _name_of(answered.author) if answered else None
    )


def _name_of(author: str) -> str:
    """An author as a mention names them: an assistant's name, or "owner"."""
    return author.removeprefix("assistant:")


def ask_question(db: Session, viewer: Viewer, data: QuestionCreate) -> CommentOut:
    """A question that needs an entry of its own: a new note entry, titled as the question,
    with the question as its first comment. Assistants' entries arrive unlisted, as always."""
    if viewer.role == "visitor":
        raise CommentNotAllowedError("Owner token or an assistant's run token required")
    draft = EntryCreate(board=data.board, title=data.question, description=data.details, kind="note")
    try:
        entry = entries_service.create_entry(db, draft, viewer)
    except (entries_service.UnknownBoardError, entries_service.BoardNotAllowedError) as error:
        raise CommentNotAllowedError(str(error)) from error
    return add_comment(db, viewer, CommentCreate(entry_id=entry.id, kind="question", text=data.question))


def list_comments(db: Session, viewer: Viewer, filters: CommentFilters) -> list[CommentOut]:
    """Newest first; one entry's thread oldest first, so it reads in order. Pass the last
    comment's created_at as `before` for the next page."""
    if viewer.role == "visitor":
        raise CommentNotAllowedError("Comments are private: owner token or an assistant's run token required")
    query = select(Comment).limit(min(filters.limit, PAGE_SIZE))
    if filters.entry_id:
        query = query.where(Comment.entry_id == filters.entry_id).order_by(Comment.created_at)
    else:
        query = query.order_by(Comment.created_at.desc())
    if filters.assistant:
        query = query.where(Comment.author == f"assistant:{filters.assistant}")
    if filters.run_id:
        query = query.where(Comment.run_id == filters.run_id)
    if filters.board:
        query = query.where(col(Comment.entry_id).in_(select(Entry.id).where(Entry.board == filters.board)))
    if filters.kind:
        query = query.where(Comment.kind == filters.kind)
    if filters.open_only:
        query = query.where(*_open_question())
    if filters.words and filters.words.strip():
        query = query.where(col(Comment.text).ilike(f"%{filters.words.strip()}%"))
    if filters.mentioning:
        # Mentions are a JSON list of names, each in quotes; names have no quotes of their own.
        query = query.where(cast(Comment.mentions, String).like(f'%"{filters.mentioning.strip()}"%'))
    if filters.before:
        query = query.where(Comment.created_at < filters.before)
    return _describe_all(db, list(db.exec(query)))


def newest_on_entry(db: Session, viewer: Viewer, entry_id: str, limit: int) -> tuple[list[CommentOut], int]:
    """An entry's newest comments, oldest of them first, and how many it has in all (list_comments
    gives a thread from its start, so a long one's latest would be missing)."""
    if viewer.role == "visitor":
        raise CommentNotAllowedError("Comments are private: owner token or an assistant's run token required")
    on_entry = Comment.entry_id == entry_id
    newest = list(db.exec(select(Comment).where(on_entry).order_by(col(Comment.created_at).desc()).limit(limit)))
    total = db.exec(select(func.count()).select_from(Comment).where(on_entry)).one()
    return _describe_all(db, newest[::-1]), total


def count_open_questions(db: Session) -> int:
    """How many questions are waiting on an answer, all of them (the list itself comes a page at a time)."""
    return db.exec(select(func.count()).select_from(Comment).where(*_open_question())).one()


def _open_question():
    """What makes a comment an open question: a question nothing has replied to yet."""
    answered = select(Comment.reply_to).where(col(Comment.reply_to).is_not(None))
    return Comment.kind == "question", col(Comment.id).not_in(answered)


class RunComments(NamedTuple):
    count: int
    last_at: datetime | None


def describe_runs_comments(db: Session, run_ids: list[str]) -> dict[str, RunComments]:
    """How many comments each run wrote, and when its last one was (for the runs' records), in one
    query; runs with none are left out."""
    query = (
        select(Comment.run_id, func.count(), func.max(Comment.created_at))
        .where(col(Comment.run_id).in_(run_ids))
        .group_by(Comment.run_id)
    )
    return {run_id: RunComments(count, last_at) for run_id, count, last_at in db.exec(query)}


def delete_comment(db: Session, comment_id: str) -> bool:
    comment = db.get(Comment, comment_id)
    if comment is None:
        return False
    db.delete(comment)
    db.commit()
    return True


def unlink_run_comments(db: Session, run_id: str) -> None:
    """Forget which run wrote these comments (a run being deleted, its comments kept). Not committed."""
    for comment in db.exec(select(Comment).where(Comment.run_id == run_id)):
        comment.run_id = None
        db.add(comment)


def delete_run_comments(db: Session, run_id: str) -> int:
    """Delete every comment a run wrote, and the replies under them. Not committed."""
    comments = list(db.exec(select(Comment).where(Comment.run_id == run_id)))
    for comment in comments:
        db.delete(comment)
    return len(comments)


def _entry_to_comment_on(db: Session, viewer: Viewer, entry_id: str) -> Entry:
    if viewer.role == "visitor":
        raise CommentNotAllowedError("Owner token or an assistant's run token required")
    entry = entries_service.get_entry(db, entry_id, viewer)
    if entry is None:
        raise CommentNotAllowedError(f"No entry {entry_id}")
    board = boards_service.get_board(db, entry.board)
    if board is None or not boards_service.can_add_to_board(viewer, board):
        raise CommentNotAllowedError(f"You're not signed on to {entry.board}, so you can't comment there")
    return entry


def _count_assistant_write(viewer: Viewer) -> None:
    if viewer.is_assistant and not record_assistant_note(viewer.assistant_name):
        raise CommentLimitError("Hourly limit on comments and plans reached for this assistant")


def _describe(db: Session, comment: Comment, entry: Entry | None = None) -> CommentOut:
    entry = entry or db.get(Entry, comment.entry_id)
    replied = db.exec(select(Comment.id).where(Comment.reply_to == comment.id).limit(1)).first()
    return _out(comment, entry, replied is not None)


def _describe_all(db: Session, comments: list[Comment]) -> list[CommentOut]:
    """_describe for a page of comments, with their entries and replies read in two queries, not two each."""
    entry_ids = {comment.entry_id for comment in comments}
    entries = {entry.id: entry for entry in db.exec(select(Entry).where(col(Entry.id).in_(entry_ids)))}
    questions = [comment.id for comment in comments if comment.kind == "question"]
    replied = set(db.exec(select(Comment.reply_to).where(col(Comment.reply_to).in_(questions)))) if questions else set()
    return [_out(comment, entries.get(comment.entry_id), comment.id in replied) for comment in comments]


def _out(comment: Comment, entry: Entry | None, replied: bool) -> CommentOut:
    return CommentOut(
        **comment.model_dump(),
        entry_title=entry.title if entry else "",
        entry_board=entry.board if entry else "",
        open=comment.kind == "question" and not replied,
    )
