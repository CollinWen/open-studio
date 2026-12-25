"""
Linq client: the studio's phone line on Linq (iMessage, RCS and SMS), through
Linq's Python SDK (linq-python): send a text to a number, show the typing
dots, check that a webhook really came from Linq, and fetch an attachment
(a picture or a voice memo) a message carried.

Knows nothing about the owner or the studio: features/texting/ decides who
may text and what is said. The key (LINQ_API_KEY) never leaves the backend.
Sending is never retried: a silent retry could send a text twice.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import httpx
from linq import LinqAPIV3

from app.config import settings

TIMEOUT_SECONDS = 30
# The largest attachment fetched (a long voice memo or a big photo).
ATTACHMENT_MAX_BYTES = 25_000_000


@dataclass(frozen=True)
class SentText:
    # The chat it went into (reuse it to stay in one thread), and the text's own id (a reaction names it).
    chat_id: str
    message_id: str


class LinqError(Exception):
    """Linq isn't set up, couldn't be reached, or refused."""


class WebhookNotGenuineError(LinqError):
    """A webhook whose signature doesn't match LINQ_WEBHOOK_SECRET."""


def is_configured() -> bool:
    """A line to send from, and the secret to check what Linq sends back: texting needs both ways."""
    return bool(settings.linq_api_key and settings.linq_phone_number and settings.linq_webhook_secret)


def send_text(to: str, text: str, chat_id: str = "") -> SentText:
    """Text one number from the studio's line. With a chat_id the text goes into that chat; without
    one, Linq starts (or finds) the chat."""
    message = {"parts": [{"type": "text", "value": text}]}
    try:
        client = _client()
        if chat_id:
            sent = client.chats.messages.send(chat_id, message=message)  # type: ignore[arg-type]
            return SentText(chat_id=chat_id, message_id=sent.message.id)
        created = client.chats.create(from_=settings.linq_phone_number, to=[to], message=message)  # type: ignore[arg-type]
        return SentText(chat_id=created.chat.id, message_id=created.chat.message.id)
    except LinqError:
        raise
    except Exception as error:
        raise LinqError(f"Linq didn't send the text: {error}") from error


def show_typing(chat_id: str) -> None:
    """The typing dots in the chat while an answer is worked out; a failure is only cosmetic."""
    try:
        _client().chats.typing.start(chat_id)
    except Exception:
        pass


def read_webhook(body: str, headers: Mapping[str, str]) -> dict[str, Any]:
    """The webhook's payload, once its signature (Standard Webhooks) checks out against the secret."""
    if not settings.linq_webhook_secret:
        raise WebhookNotGenuineError("LINQ_WEBHOOK_SECRET isn't set, so no webhook can be checked")
    try:
        # unwrap checks the signature and the timestamp (an old delivery replayed is refused).
        _client().webhooks.unwrap(body, headers=dict(headers), key=settings.linq_webhook_secret)
    except Exception as error:
        raise WebhookNotGenuineError(f"Webhook signature didn't match: {error}") from error
    # The plain payload, so the studio reads only the few fields it needs, whatever else a version adds.
    return json.loads(body)


def fetch_attachment(url: str) -> bytes:
    """An attachment's bytes, from the short-lived address Linq put in the webhook."""
    try:
        with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=True) as http:
            with http.stream("GET", url) as response:
                response.raise_for_status()
                content = b""
                for chunk in response.iter_bytes():
                    content += chunk
                    if len(content) > ATTACHMENT_MAX_BYTES:
                        raise LinqError("Attachment is too large to read")
                return content
    except LinqError:
        raise
    except Exception as error:
        raise LinqError(f"Couldn't fetch the attachment: {error}") from error


def _client() -> LinqAPIV3:
    if not settings.linq_api_key:
        raise LinqError("Texting is off: LINQ_API_KEY isn't set")
    return LinqAPIV3(api_key=settings.linq_api_key, timeout=TIMEOUT_SECONDS, max_retries=0)
