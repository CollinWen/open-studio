"""
Texting service: what happens when Linq posts a webhook. Only a genuine one
(signed with LINQ_WEBHOOK_SECRET) is read; only a new text, from the owner's
linked phone, alone in a chat with the studio, is answered; a text delivered
twice is answered once, even when the second comes while the first is still
being answered (the message is claimed, by Linq's id, before any work starts).
A thumbs-up reaction from the linked phone may approve what the studio asked
about (owner_approval.py). Anything else is quietly ignored, so a stranger who
texts the studio's line learns nothing. The sender's number is the only check
on who is texting: the owner accepted that (SMS numbers can be faked, but a
faker never sees the replies).

The answer is worked out in the background (conversation.py), so Linq gets its
reply at once. Linking the phone is phone_linking.py. Used by texting/routes.py.
"""

import logging
import threading
from collections.abc import Callable, Mapping
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from app.config import settings
from app.features.texting import owner_approval
from app.features.texting.conversation import answer_reaction, answer_text
from app.features.texting.models import PhoneLink, TextMessage
from app.features.texting.phone_linking import BadPhoneNumberError, linked_phone, normalize_phone
from app.integrations import linq_client

log = logging.getLogger(__name__)


def receive_webhook(db: Session, body: str, headers: Mapping[str, str]) -> str:
    """Check and act on one webhook; returns what was done (for the log and tests).
    Raises linq_client.WebhookNotGenuineError for one that isn't from Linq."""
    payload = linq_client.read_webhook(body, headers)
    if payload.get("event_type") == "reaction.added":
        return _receive_reaction(db, payload.get("data") or {})
    if payload.get("event_type") != "message.received":
        return "ignored: not a new message"
    message = payload.get("data") or {}
    if message.get("direction", "inbound") != "inbound":
        return "ignored: sent by the studio"
    link = linked_phone(db)
    if link is None or not _from_phone(message, link.phone):
        return "ignored: not the owner's linked phone"
    chat = message.get("chat") or {}
    if chat.get("is_group"):
        return "ignored: a group chat"
    claimed = _claim(db, link.phone, str(message.get("id") or payload.get("event_id") or ""))
    if claimed is None:
        return "ignored: already answered"
    chat_id = str(chat.get("id") or link.chat_id)
    _remember_chat(db, link, chat_id)
    _answer(link.phone, chat_id, message.get("parts") or [], claimed)
    return "answering"


def _claim(db: Session, phone: str, message_id: str) -> str | None:
    """Write the incoming text's row now, before any work, and return its id; None when another
    delivery of the same message already did (the unique message id refuses a second row)."""
    row = TextMessage(phone=phone, direction="in", linq_message_id=message_id or None)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return None
    return row.id


def _receive_reaction(db: Session, reaction: dict[str, Any]) -> str:
    link = linked_phone(db)
    handle = str((reaction.get("from_handle") or {}).get("handle") or reaction.get("from") or "")
    if link is None or reaction.get("is_from_me") or not _is_phone(handle, link.phone):
        return "ignored: not the owner's linked phone"
    if not owner_approval.is_thumbs_up(str(reaction.get("reaction_type") or ""), str(reaction.get("custom_emoji") or "")):
        return "ignored: not a thumbs-up"
    chat_id = str(reaction.get("chat_id") or link.chat_id)
    _in_background(answer_reaction, link.phone, chat_id, str(reaction.get("message_id") or ""))
    return "approving"


def _from_phone(message: dict[str, Any], phone: str) -> bool:
    return _is_phone(str((message.get("sender_handle") or {}).get("handle") or ""), phone)


def _is_phone(handle: str, phone: str) -> bool:
    try:
        return normalize_phone(handle) == phone
    except BadPhoneNumberError:
        return False


def _remember_chat(db: Session, link: PhoneLink, chat_id: str) -> None:
    if chat_id and chat_id != link.chat_id:
        link.chat_id = chat_id
        db.add(link)
        db.commit()


def _answer(phone: str, chat_id: str, parts: list[dict[str, Any]], text_id: str) -> None:
    _in_background(answer_text, phone, chat_id, parts, text_id)


def _in_background(work: Callable[..., None], *arguments: Any) -> None:
    """Run the answer off the webhook's thread, so Linq gets its reply at once (tests run it in place)."""
    if not settings.text_in_background:
        work(*arguments)
        return

    def run_quietly() -> None:
        try:
            work(*arguments)
        except Exception:
            log.exception("Couldn't answer a text")

    threading.Thread(target=run_quietly, daemon=True).start()
