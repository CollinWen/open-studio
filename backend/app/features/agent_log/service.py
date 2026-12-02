"""
Agent log service: an agent writing a line about its work (or its status),
and anyone reading the log, newest first: everything, or narrowed by agent,
board, type of line, words in the text and run.

A line can answer an earlier one (reply_to) and address teammates as @name
(agent_log/mentions.py); anyone can read the lines that mention one agent, so
each agent has an inbox, and a whole thread. A mention can wake the agent
it addresses (start a run for it: runs/wakes.py), if the owner set it to.

An agent writes only about boards it's signed on to (a line about an entry
is about that entry's board too), and only within its hourly log limit. A
line that names no board, on a run that reaches only one, is written there. Setting a status changes the agent's status line
(agents/service.py) and logs it too, so the log is the whole story.
Used by agent_log/routes.py and agent_server/log_tools.py.
"""

from datetime import datetime

from sqlalchemy import String, cast, func
from sqlmodel import Session, select

from app.auth.agent_write_limit import record_agent_log_line
from app.auth.viewer import Viewer
from app.features.agent_log.mentions import find_mentions
from app.features.agent_log.models import AgentLogLine
from app.features.agent_log.schemas import LogLineCreate, LogLineOut
from app.features.agents import service as agents_service
from app.features.boards import service as boards_service
from app.features.entries import service as entries_service
from app.features.runs import wakes

PAGE_SIZE = 50


class LogNotAllowedError(Exception):
    """The line can't be written; the message says why."""


class LogLimitError(Exception):
    """The agent has written as many lines as it may this hour."""


def add_line(db: Session, viewer: Viewer, data: LogLineCreate) -> LogLineOut:
    if not viewer.is_agent:
        raise LogNotAllowedError("Only agents write to the agent log")
    entry = None
    if data.entry_id is not None:
        entry = entries_service.get_entry(db, data.entry_id, viewer)
        if entry is None:
            raise LogNotAllowedError(f"No entry {data.entry_id}")
    answered = None
    if data.reply_to is not None:
        answered = db.get(AgentLogLine, data.reply_to)
        if answered is None:
            raise LogNotAllowedError(f"No log line {data.reply_to}")
    if viewer.is_run and data.board is None and entry is None:
        # A run on one board puts its unplaced lines (a status, a plan) there.
        data = data.model_copy(update={"board": viewer.run_board})
    for slug in {data.board, entry.board if entry else None} - {None}:
        _check_can_write_about(db, viewer, slug)
    if not record_agent_log_line(viewer.agent_name):
        raise LogLimitError("Hourly log limit reached for this agent")

    mentions = find_mentions(
        data.text, agents_service.agent_names(db), viewer.agent_name, answered.agent if answered else None
    )
    line = AgentLogLine(
        agent=viewer.agent_name, run_id=viewer.run_id or None, mentions=mentions, **data.model_dump()
    )
    db.add(line)
    db.commit()
    db.refresh(line)
    if line.mentions:
        wakes.wake_for_line(db, line.mentions, line.agent, line.run_id, line.id, line.board, line.text)
    return _describe(db, viewer, line)


def _check_can_write_about(db: Session, viewer: Viewer, slug: str) -> None:
    board = boards_service.get_board(db, slug)
    if board is None:
        raise LogNotAllowedError(f"No board {slug}")
    if not boards_service.can_add_to_board(viewer, board):
        raise LogNotAllowedError(f"You're not signed on to {slug}")


def set_status(db: Session, viewer: Viewer, text: str, board: str | None = None) -> LogLineOut:
    """Change the agent's status line and log it."""
    line = add_line(db, viewer, LogLineCreate(board=board, type="status", text=text))
    agents_service.set_status(db, viewer.agent_name, text)
    return line


def list_lines(
    db: Session,
    viewer: Viewer,
    agent: str | None = None,
    board: str | None = None,
    line_type: str | None = None,
    words: str | None = None,
    run_id: str | None = None,
    mentioning: str | None = None,
    reply_to: str | None = None,
    before: datetime | None = None,
    limit: int = PAGE_SIZE,
) -> list[LogLineOut]:
    """Newest first. `words` matches anywhere in the text, ignoring case; `mentioning` keeps the
    lines addressed to one agent (or "owner"); `reply_to` keeps the answers to one line.
    Pass the oldest line's created_at as `before` for the next page."""
    query = select(AgentLogLine).order_by(AgentLogLine.created_at.desc()).limit(min(limit, PAGE_SIZE))
    if agent:
        query = query.where(AgentLogLine.agent == agent)
    if board:
        query = query.where(AgentLogLine.board == board)
    if line_type:
        query = query.where(AgentLogLine.type == line_type)
    if words and words.strip():
        query = query.where(AgentLogLine.text.ilike(f"%{words.strip()}%"))
    if run_id:
        query = query.where(AgentLogLine.run_id == run_id)
    if mentioning:
        # Mentions are a JSON list of names, each in quotes; names have no quotes of their own.
        query = query.where(cast(AgentLogLine.mentions, String).like(f'%"{mentioning.strip()}"%'))
    if reply_to:
        query = query.where(AgentLogLine.reply_to == reply_to)
    if before:
        query = query.where(AgentLogLine.created_at < before)
    return [_describe(db, viewer, line) for line in db.exec(query)]


def _describe(db: Session, viewer: Viewer, line: AgentLogLine) -> LogLineOut:
    entry = entries_service.get_entry(db, line.entry_id, viewer) if line.entry_id else None
    return LogLineOut(
        **line.model_dump(),
        entry_title=entry.title if entry else None,
        replies=db.exec(select(func.count()).where(AgentLogLine.reply_to == line.id)).one(),
    )
