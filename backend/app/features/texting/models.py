"""
Texting tables: the owner's phone linked to the studio (and one waiting for its
code), the texts between them, kept so the studio remembers what was said a
moment ago, and the actions waiting on the owner's OK.
"""

from datetime import datetime, timezone
from uuid import uuid4

from sqlmodel import Field, SQLModel

OWNER_PHONE = "owner"
PENDING_PHONE = "pending"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class PhoneLink(SQLModel, table=True):
    # Two rows at most: OWNER_PHONE, the phone in use, and PENDING_PHONE, one a code was texted to
    # and not yet typed back. The phone in use stays until the new one's code comes back.
    id: str = Field(default=OWNER_PHONE, primary_key=True)
    # E.164, e.g. "+15551234567".
    phone: str
    # "waiting" (the pending phone) or "linked" (the phone in use).
    state: str = "waiting"
    # The code's SHA-256, when it was sent, and how many wrong codes were typed since.
    code_hash: str = ""
    code_sent_at: datetime | None = None
    wrong_codes: int = 0
    linked_at: datetime | None = None
    # Linq's chat with the phone, so answers stay in one thread.
    chat_id: str = ""


class TextMessage(SQLModel, table=True):
    id: str = Field(default_factory=lambda: uuid4().hex, primary_key=True)
    phone: str = Field(index=True)
    # "in": from the owner. "out": the studio's answer.
    direction: str
    # What was said; for a text that carried pictures or a voice memo, what the studio read from them too.
    # Empty while an incoming text is still being read.
    text: str = ""
    # Linq's id for an incoming message, unique: the row is written as the webhook arrives, before any
    # work, so a delivery repeated while the first is still being answered finds it and stops.
    linq_message_id: str | None = Field(default=None, unique=True)
    created_at: datetime = Field(default_factory=_now, index=True)


class HeldAction(SQLModel, table=True):
    """A tool call the texting model asked for that waits on the owner's OK (owner_approval.py):
    publishing or starting a run. It runs only on a 👍 on the studio's question, or a "yes" reply."""

    id: str = Field(default_factory=lambda: uuid4().hex, primary_key=True)
    phone: str = Field(index=True)
    tool: str
    # The tool's arguments, as the model sent them (JSON).
    arguments: str
    # What it will do, in the studio's own words (never the model's), as the owner is asked about it.
    describes: str = ""
    # The studio's text that asked for the OK (Linq's message id), once sent; a 👍 on it approves.
    asked_in: str = Field(default="", index=True)
    created_at: datetime = Field(default_factory=_now)
