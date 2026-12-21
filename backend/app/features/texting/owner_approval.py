"""
Owner approval: the studio's actions by text that wait for the owner's OK,
enforced here and not left to the model. Held instead of done: publishing (an
entry added or changed to unlisted or public), changing an entry visitors can
already see, starting a run, and a comment or new entry that would start an
assistant's run through its trigger.

The studio, not the model, says what waits: its answer ends with a line it
writes from the held call itself (the entry's title, the assistant and task),
and only a 👍 on that text, or a short "yes" reply to it, runs what it names.
Anything else the owner texts drops it, and so does waiting APPROVAL_MINUTES.
The model reads text written by others (assistants' comments, outside pages),
so nothing it writes can ask for, describe or give the OK.

Used by texting/conversation.py.
"""

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlmodel import Session, col, delete, select

from app.database import engine
from app.features.comments import service as comments_service
from app.features.entries import service as entries_service
from app.features.runs import trigger_firing
from app.features.texting.models import HeldAction
from app.features.texting.studio_tools import run_tool
from app.features.texting.tool_kit import OWNER

APPROVAL_MINUTES = 30
VISIBLE = {"unlisted", "public"}
# A reply that means "go ahead", once lowercased and stripped of punctuation; or a lone 👍, any skin tone.
YES_WORDS = {"yes", "y", "yep", "yeah", "yup", "ok", "okay", "k", "sure", "go", "go ahead", "do it"}
THUMBS_UP = re.compile("^\U0001F44D[\U0001F3FB-\U0001F3FF]?$")
LIKE = "like"


def approval_needed(tool: str, arguments: str) -> str | None:
    """What this call would do, in plain words, when it needs the owner's OK; None when it doesn't."""
    try:
        given = json.loads(arguments or "{}")
    except ValueError:
        return None
    if not isinstance(given, dict):
        return None
    with Session(engine) as db:
        if tool == "start_run":
            task = f": \u201c{given['task']}\u201d" if given.get("task") else ""
            return f"start a run for {given.get('assistant')}{task}"
        if tool == "add_entry":
            return _adding(db, given)
        if tool == "update_entry":
            return _changing(db, given)
        if tool == "comment_on_entry":
            return _commenting(db, given)
    return None


def hold(phone: str, tool: str, arguments: str, describes: str) -> str:
    """Keep the call for the owner's OK; what the model hears back."""
    with Session(engine) as db:
        db.add(HeldAction(phone=phone, tool=tool, arguments=arguments or "{}", describes=describes))
        db.commit()
    return (
        f"Held for the owner's OK, not done: {describes}. The studio asks them itself, in a line under your "
        "answer; don't ask for the OK yourself. Say briefly what you prepared."
    )


def asking_line(phone: str) -> str:
    """The line the studio adds under its answer for what was held while it was written; "" for none."""
    waiting = [action.describes for action in held_actions(phone, asked_in="")]
    return f"Waiting for your OK: {'; '.join(waiting)}. A 👍 on this text or a yes goes ahead." if waiting else ""


def mark_asked(phone: str, message_id: str) -> None:
    """The studio's text that asked: a 👍 on it approves what it named."""
    if not message_id:
        return
    with Session(engine) as db:
        for action in db.exec(select(HeldAction).where(HeldAction.phone == phone, HeldAction.asked_in == "")):
            action.asked_in = message_id
            db.add(action)
        db.commit()


def is_yes(said: str) -> bool:
    text = said.strip()
    return bool(THUMBS_UP.match(text)) or re.sub(r"[^\w\s]", "", text.lower()).strip() in YES_WORDS


def is_thumbs_up(reaction_type: str, custom_emoji: str) -> bool:
    return reaction_type == LIKE or (reaction_type == "custom" and bool(THUMBS_UP.match(custom_emoji.strip())))


def held_actions(phone: str, asked_in: str | None = None) -> list[HeldAction]:
    """What waits on this phone's OK and hasn't run out. asked_in: only what one text asked about ("" for
    what hasn't been asked yet); None for what the owner has been asked about, in any text."""
    since = datetime.now(timezone.utc) - timedelta(minutes=APPROVAL_MINUTES)
    with Session(engine) as db:
        query = select(HeldAction).where(HeldAction.phone == phone, col(HeldAction.created_at) >= since)
        query = query.where(HeldAction.asked_in != "") if asked_in is None else query.where(HeldAction.asked_in == asked_in)
        return list(db.exec(query.order_by(col(HeldAction.created_at))))


def run_approved(actions: list[HeldAction]) -> str:
    """Run what the owner approved, and say plainly what happened."""
    lines = [_said(action, run_tool(action.tool, action.arguments)) for action in actions]
    # Whatever else was waiting is dropped too: the owner has answered, and an old ask shouldn't linger.
    for phone in {action.phone for action in actions}:
        drop_held(phone)
    return "\n".join(lines)


def drop_held(phone: str, only_unasked: bool = False) -> None:
    with Session(engine) as db:
        query = delete(HeldAction).where(HeldAction.phone == phone)
        if only_unasked:
            query = query.where(HeldAction.asked_in == "")
        db.exec(query)  # type: ignore[call-overload]
        db.commit()


def _adding(db: Session, given: dict[str, Any]) -> str | None:
    title, board = given.get("title") or "the new entry", given.get("board") or "home"
    runs = trigger_firing.would_start_for_entry(db, board, given.get("tags") or [], OWNER.added_by)
    visibility = given.get("visibility")
    if visibility not in VISIBLE and not runs:
        return None
    seen = f" as {visibility}" if visibility in VISIBLE else ""
    return f"add \u201c{title}\u201d to {board}{seen}{_starting(runs)}"


def _changing(db: Session, given: dict[str, Any]) -> str | None:
    entry = entries_service.get_entry(db, str(given.get("entry_id") or ""), OWNER)
    if entry is None:
        return None  # the tool will say there's no such entry
    visibility = given.get("visibility")
    if visibility in VISIBLE and visibility != entry.visibility:
        return f"make \u201c{entry.title}\u201d {visibility}"
    if entry.visibility in VISIBLE and visibility != "private":
        changed = ", ".join(sorted(name for name in given if name != "entry_id")) or "it"
        return f"change the {changed} of \u201c{entry.title}\u201d, which visitors can see"
    return None


def _commenting(db: Session, given: dict[str, Any]) -> str | None:
    entry = entries_service.get_entry(db, str(given.get("entry_id") or ""), OWNER)
    if entry is None:
        return None
    mentions = comments_service.addressed_by(db, OWNER, str(given.get("text") or ""), given.get("reply_to"))
    runs = trigger_firing.would_start_for_comment(db, mentions, "owner", entry.board)
    return f"comment on \u201c{entry.title}\u201d{_starting(runs)}" if runs else None


def _starting(runs: list[str]) -> str:
    return f", which starts a run for {', '.join(runs)}" if runs else ""


def _said(action: HeldAction, result: str) -> str:
    if result.startswith("Problem:"):
        return f"Couldn't {action.describes}: {result.removeprefix('Problem:').strip()}"
    done: dict[str, Any] = json.loads(result)
    if done.get("link"):
        return f"Done: {action.describes}. {done['link']}"
    return f"Done: {action.describes}."
