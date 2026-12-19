"""
Owner approval: the studio's actions by text that wait for the owner's OK,
enforced here and not left to the model. Publishing (an entry added or changed
to unlisted or public) and starting a run are held instead of done; the studio
asks in one line, and a 👍 on that text, or a short "yes" reply, runs them.
Anything else the owner texts drops them, and so does waiting APPROVAL_MINUTES.

The model reads text written by others (assistants' comments, outside pages),
so words there could ask it to publish or start a run; only the owner's own
reaction or reply can. Used by texting/conversation.py.
"""

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlmodel import Session, col, delete, select

from app.database import engine
from app.features.texting.models import HeldAction
from app.features.texting.studio_tools import run_tool

APPROVAL_MINUTES = 30
VISIBLE = {"unlisted", "public"}
# A reply that means "go ahead", once lowercased and stripped of punctuation.
YES_WORDS = {"yes", "y", "yep", "yeah", "yup", "ok", "okay", "k", "sure", "go", "go ahead", "do it", "👍"}
LIKE = "like"


def needs_approval(tool: str, arguments: str) -> bool:
    """True for starting a run, and for adding or changing an entry so visitors can see it."""
    if tool == "start_run":
        return True
    if tool in ("add_entry", "update_entry"):
        try:
            given = json.loads(arguments or "{}")
        except ValueError:
            return False
        return isinstance(given, dict) and given.get("visibility") in VISIBLE
    return False


def hold(phone: str, tool: str, arguments: str) -> str:
    """Keep the action for the owner's OK; what the model hears back."""
    with Session(engine) as db:
        db.add(HeldAction(phone=phone, tool=tool, arguments=arguments or "{}"))
        db.commit()
    return (
        "Waiting for the owner's OK: nothing was done yet. Ask them in one short line exactly what will happen "
        "(which entry is published, or which assistant runs on what), and that a 👍 on your text or a yes goes ahead."
    )


def mark_asked(phone: str, message_id: str) -> None:
    """The studio's text that asked: a 👍 on it approves what was held while it was written."""
    if not message_id:
        return
    with Session(engine) as db:
        for action in db.exec(select(HeldAction).where(HeldAction.phone == phone, HeldAction.asked_in == "")):
            action.asked_in = message_id
            db.add(action)
        db.commit()


def is_yes(said: str) -> bool:
    return re.sub(r"[^\w\s👍]", "", said.lower()).strip() in YES_WORDS or said.strip().startswith("👍")


def is_thumbs_up(reaction_type: str, custom_emoji: str) -> bool:
    return reaction_type == LIKE or (reaction_type == "custom" and custom_emoji.startswith("👍"))


def held_actions(phone: str, asked_in: str | None = None) -> list[HeldAction]:
    """What waits on this phone's OK and hasn't run out; only what one text asked about, if given."""
    since = datetime.now(timezone.utc) - timedelta(minutes=APPROVAL_MINUTES)
    with Session(engine) as db:
        query = select(HeldAction).where(HeldAction.phone == phone, col(HeldAction.created_at) >= since)
        if asked_in is not None:
            query = query.where(HeldAction.asked_in == asked_in)
        return list(db.exec(query.order_by(col(HeldAction.created_at))))


def run_approved(actions: list[HeldAction]) -> str:
    """Run what the owner approved, and say plainly what happened."""
    lines = [_say(action.tool, run_tool(action.tool, action.arguments)) for action in actions]
    # Whatever else was waiting is dropped too: the owner has answered, and an old ask shouldn't linger.
    for phone in {action.phone for action in actions}:
        drop_held(phone)
    return "\n".join(lines)


def drop_held(phone: str) -> None:
    with Session(engine) as db:
        db.exec(delete(HeldAction).where(HeldAction.phone == phone))  # type: ignore[call-overload]
        db.commit()


def _say(tool: str, result: str) -> str:
    if result.startswith("Problem:"):
        return f"Couldn't do that: {result.removeprefix('Problem:').strip()}"
    done: dict[str, Any] = json.loads(result)
    if tool == "start_run":
        return f"Started a run for {done.get('assistant')}: {done.get('link')}"
    verb = "Added" if tool == "add_entry" else "Changed"
    return f"{verb} \u201c{done.get('title')}\u201d, now {done.get('visibility')}: {done.get('link')}"
