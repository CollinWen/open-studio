"""
Reading tools: what the studio can look up when the owner texts it: the
boards, a search, the newest entries, one entry with its comments, the
questions waiting on the owner, the assistants and the latest runs. Each reads
as the owner, through the features' services.

Listed by studio_tools.py. The tools that change things are changing_tools.py.
"""

from typing import Any

from sqlmodel import Session

from app.features.assistants import service as assistants_service
from app.features.boards import service as boards_service
from app.features.comments import service as comments_service
from app.features.comments.service import CommentFilters
from app.features.entries import service as entries_service
from app.features.runs import service as runs_service
from app.features.search import service as search_service
from app.features.texting.tool_kit import OWNER, TextTool, ToolProblem, describe_entry, parameters, text

SEARCH_SHOWN = 8
RECENT_MOST = 20
COMMENTS_SHOWN = 30
RUNS_SHOWN = 10


def list_boards(db: Session) -> list[dict[str, Any]]:
    return [
        {"slug": board.slug, "name": board.name, "brief": board.description, "assistants": board.assistants}
        for board in boards_service.list_boards(db)
    ]


def search_studio(db: Session, query: str, board: str = "") -> list[dict[str, Any]]:
    found = search_service.search_entries(db, query, OWNER, board=board or None)
    return [describe_entry(entry) for entry in found[:SEARCH_SHOWN]]


def list_recent_entries(db: Session, board: str = "", limit: int = 8) -> list[dict[str, Any]]:
    entries, _ = entries_service.list_entry_page(db, OWNER, board or None, max(1, min(limit, RECENT_MOST)))
    return [describe_entry(entry) for entry in entries]


def get_entry(db: Session, entry_id: str) -> dict[str, Any]:
    entry = entries_service.get_entry(db, entry_id, OWNER)
    if entry is None:
        raise ToolProblem(f"No entry {entry_id}")
    thread = comments_service.list_comments(db, OWNER, CommentFilters(entry_id=entry_id))
    return {
        **describe_entry(entry, full=True),
        "media": [{"type": item["type"], "url": item["url"]} for item in entry.media],
        "comments": [
            {"id": c.id, "author": c.author, "kind": c.kind, "text": c.text, "reply_to": c.reply_to}
            for c in thread[-COMMENTS_SHOWN:]
        ],
    }


def list_open_questions(db: Session) -> list[dict[str, Any]]:
    """The questions assistants asked that nobody has answered yet."""
    waiting = comments_service.list_comments(db, OWNER, CommentFilters(kind="question", open_only=True))
    return [
        {"id": c.id, "entry_id": c.entry_id, "entry": c.entry_title, "board": c.entry_board, "from": c.author, "question": c.text}
        for c in waiting[:COMMENTS_SHOWN]
    ]


def list_assistants(db: Session) -> list[dict[str, Any]]:
    return [
        {
            "name": a.name,
            "for": a.description,
            "paused": not a.active,
            "boards": a.boards,
            "addons": a.addons,
            "lead": a.lead,
            "led_by": a.led_by,
        }
        for a in assistants_service.list_assistants(db, for_owner=True)
    ]


def list_runs(db: Session, assistant: str = "") -> list[dict[str, Any]]:
    return [
        {
            "id": run.id,
            "assistant": run.assistant,
            "state": run.state,
            "status": run.status,
            "task": run.task,
            "started": run.created_at.isoformat(timespec="minutes"),
            "summary": run.summary,
            "added_entries": run.added,
        }
        for run in runs_service.list_runs(db, assistant or None)[:RUNS_SHOWN]
    ]


BOARD = text("A board's slug (list_boards); empty for every board.")

READING_TOOLS = [
    TextTool("list_boards", "The studio's boards: slug, name, brief and the assistants signed on.", parameters({}), list_boards),
    TextTool(
        "search_studio",
        "Entries matching words or a meaning, best first (private and unlisted ones too).",
        parameters({"query": text("What to look for."), "board": BOARD}, ["query"]),
        search_studio,
    ),
    TextTool(
        "list_recent_entries",
        "The newest entries, pinned ones first.",
        parameters({"board": BOARD, "limit": {"type": "integer", "description": "How many, at most 20."}}),
        list_recent_entries,
    ),
    TextTool(
        "get_entry",
        "One entry in full: its description, media and comment thread.",
        parameters({"entry_id": text("The entry's id.")}, ["entry_id"]),
        get_entry,
    ),
    TextTool("list_open_questions", "Questions assistants asked that wait on the owner.", parameters({}), list_open_questions),
    TextTool("list_assistants", "The assistants: what each is for, its boards and add-ons, and whether it's paused.", parameters({}), list_assistants),
    TextTool(
        "list_runs",
        "The latest runs (an assistant's sessions), newest first: state, status line, task and summary.",
        parameters({"assistant": text("Only this assistant's runs; empty for all.")}),
        list_runs,
    ),
]
