"""
Active assistants: the assistant a run token names, if it's still there and not
paused, noting when it was last seen (at most once a minute, so reads stay
cheap).

Used by auth/viewer.py on every request that carries a run token. Kept apart
from service.py so auth can use it without pulling in the boards feature.
Assistants have no token of their own: every token is a run (features/runs/).
"""

from datetime import datetime, timedelta, timezone

from sqlmodel import Session

from app.features.assistants.models import Assistant

SEEN_EVERY = timedelta(minutes=1)


def find_active_assistant_by_name(db: Session, name: str) -> Assistant | None:
    """The assistant a run token names, if it's still there and not paused. Notes that it was seen."""
    assistant = db.get(Assistant, name)
    if assistant is None or not assistant.active:
        return None
    _note_seen(db, assistant)
    return assistant


def _note_seen(db: Session, assistant: Assistant) -> None:
    now = datetime.now(timezone.utc)
    last = assistant.last_seen_at
    if last is not None and last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)  # SQLite gives times back without a zone
    if last is None or now - last >= SEEN_EVERY:
        assistant.last_seen_at = now
        db.add(assistant)
        db.commit()
