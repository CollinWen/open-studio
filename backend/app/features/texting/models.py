"""
Texting tables: the owner's phone linked to the studio (one at most), and the
texts between them, kept so the studio remembers what was said a moment ago.
"""

from datetime import datetime, timezone
from uuid import uuid4

from sqlmodel import Field, SQLModel

OWNER_PHONE = "owner"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class PhoneLink(SQLModel, table=True):
    # One row at most: the owner's phone.
    id: str = Field(default=OWNER_PHONE, primary_key=True)
    # E.164, e.g. "+15551234567".
    phone: str
    # "waiting": a code was texted and not yet typed back on the settings page. "linked": in use.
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
    text: str
    # Linq's id for an incoming message, so a webhook delivered twice is answered once.
    linq_message_id: str = Field(default="", index=True)
    created_at: datetime = Field(default_factory=_now, index=True)
