"""
Changing tools: what the studio can do when the owner texts it: add an entry
(from words, a link it reads, or the pictures just sent), change one
(publish, pin, retitle, move, retag), comment on one or answer a question,
and start an assistant's run on the launcher. Each acts as the owner, through
the features' services, so the same rules hold as on the site. Nothing here
deletes: that stays on the site.

Listed by studio_tools.py. Looking things up is reading_tools.py.
"""

from pathlib import Path
from typing import Any

from sqlmodel import Session

from app.config import settings
from app.features.capture.service import capture_link
from app.features.comments import service as comments_service
from app.features.comments.schemas import CommentCreate
from app.features.entries import service as entries_service
from app.features.entries.schemas import EntryCreate, EntryUpdate, MediaItem
from app.features.entry_links import service as links_service
from app.features.runs import service as runs_service
from app.features.runs.schemas import RunCreate
from app.features.texting.tool_kit import OWNER, TextTool, ToolProblem, describe_entry, parameters, site_link, text

VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov"}
ENTRY_FIELDS = ("title", "description", "kind", "source_url", "source_name", "tags", "visibility", "board", "pinned")


def add_entry(
    db: Session,
    title: str = "",
    description: str = "",
    board: str = "home",
    kind: str = "note",
    source_url: str = "",
    source_name: str = "",
    tags: list[str] | None = None,
    visibility: str = "private",
    pinned: bool = False,
    media_urls: list[str] | None = None,
    builds_on: list[str] | None = None,
) -> dict[str, Any]:
    read = _read_link(source_url) if source_url and not title else {}
    earlier = [_entry(db, entry_id) for entry_id in builds_on or []]
    data = EntryCreate(
        title=title or read.get("title") or "Untitled",
        description=description or read.get("description", ""),
        kind=read.get("kind") or kind,
        source_url=read.get("source_url") or source_url,
        source_name=source_name or read.get("source_name", ""),
        occurred_at=read.get("occurred_at"),
        media=[_media(url) for url in media_urls or []] + read.get("media", []),
        board=board,
        tags=tags or [],
        visibility=visibility,  # type: ignore[arg-type]
        pinned=pinned,
    )
    try:
        entry = entries_service.create_entry(db, data, OWNER)
    except (entries_service.UnknownBoardError, entries_service.BoardNotAllowedError) as error:
        raise ToolProblem(str(error)) from error
    for earlier_entry in earlier:
        links_service.add_builds_on(db, OWNER, entry, earlier_entry, "")
    return describe_entry(entry)


def update_entry(db: Session, entry_id: str, **changes: Any) -> dict[str, Any]:
    entry = _entry(db, entry_id)
    sent = {name: value for name, value in changes.items() if name in ENTRY_FIELDS and value is not None}
    if not sent:
        raise ToolProblem("Nothing to change")
    try:
        return describe_entry(entries_service.update_entry(db, entry, EntryUpdate(**sent), OWNER))
    except (entries_service.UnknownBoardError, entries_service.BoardNotAllowedError) as error:
        raise ToolProblem(str(error)) from error


def comment_on_entry(db: Session, entry_id: str, text: str, reply_to: str = "") -> dict[str, Any]:
    data = CommentCreate(entry_id=entry_id, text=text, reply_to=reply_to or None)
    try:
        comment = comments_service.add_comment(db, OWNER, data)
    except (comments_service.CommentNotAllowedError, comments_service.CommentLimitError) as error:
        raise ToolProblem(str(error)) from error
    return {"id": comment.id, "entry_id": comment.entry_id, "addressed_to": comment.mentions}


def start_run(db: Session, assistant: str, task: str = "", boards: list[str] | None = None) -> dict[str, Any]:
    if not settings.public_api_url:
        raise ToolProblem("Runs can't be started by text until PUBLIC_API_URL is set")
    data = RunCreate(assistant=assistant, boards=boards or ["*"], task=task, launch=True)
    try:
        run, _token = runs_service.start_run(db, data, OWNER, settings.public_api_url)
    except runs_service.RunNotAllowedError as error:
        raise ToolProblem(str(error)) from error
    return {"run": run.id, "assistant": run.assistant, "ends": run.expires_at.isoformat(timespec="minutes"), "link": site_link(f"/studio/runs/{run.id}")}


def _entry(db: Session, entry_id: str):
    entry = entries_service.get_entry(db, entry_id, OWNER)
    if entry is None:
        raise ToolProblem(f"No entry {entry_id}")
    return entry


def _read_link(url: str) -> dict[str, Any]:
    """What the studio reads from a link (as pasting it in the entry form does); nothing if it can't."""
    try:
        captured = capture_link(url)
    except Exception:
        return {}
    return captured.model_dump(exclude={"media"}) | {"media": list(captured.media)}


def _media(url: str) -> MediaItem:
    kind = "video" if Path(url.split("?")[0]).suffix.lower() in VIDEO_EXTENSIONS else "image"
    return MediaItem(type=kind, url=url)


ENTRY_ID = text("The entry's id.")
VISIBILITY = {"type": "string", "enum": ["private", "unlisted", "public"], "description": "Who sees it."}
WORDS = {"type": "array", "items": {"type": "string"}}

CHANGING_TOOLS = [
    TextTool(
        "add_entry",
        "Add an entry. With a source_url and no title the studio reads the link and fills in title, "
        "description, date and pictures. media_urls: pictures or videos sent in this conversation. "
        "builds_on: ids of earlier entries it extends. Tags left empty are suggested. Private unless asked.",
        parameters(
            {
                "title": text("Its title."),
                "description": text("Why it's here, in a few plain sentences."),
                "board": text("A board's slug; home unless the owner says otherwise."),
                "kind": text("note, link, book, paper, video, project, sketch, ..."),
                "source_url": text("The link it's about, if any."),
                "source_name": text("Who made it."),
                "tags": WORDS,
                "visibility": VISIBILITY,
                "pinned": {"type": "boolean"},
                "media_urls": WORDS,
                "builds_on": WORDS,
            }
        ),
        add_entry,
    ),
    TextTool(
        "update_entry",
        "Change an entry: only the fields given. Publishing is visibility public.",
        parameters(
            {
                "entry_id": ENTRY_ID,
                "title": text("New title."),
                "description": text("New description (the whole of it)."),
                "kind": text("New kind."),
                "source_url": text("New link."),
                "source_name": text("Who made it."),
                "tags": WORDS,
                "visibility": VISIBILITY,
                "board": text("Move it to this board."),
                "pinned": {"type": "boolean"},
            },
            ["entry_id"],
        ),
        update_entry,
    ),
    TextTool(
        "comment_on_entry",
        "Add the owner's comment to an entry's thread; reply_to answers a comment or question. "
        "Write @name to hand an assistant something.",
        parameters({"entry_id": ENTRY_ID, "text": text("The comment."), "reply_to": text("The comment it answers.")}, ["entry_id", "text"]),
        comment_on_entry,
    ),
    TextTool(
        "start_run",
        "Start a session for an assistant now, in a sandbox, with a task in the owner's words.",
        parameters(
            {"assistant": text("The assistant's name."), "task": text("What this run is for."), "boards": WORDS},
            ["assistant"],
        ),
        start_run,
    ),
]
