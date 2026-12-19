"""
Texting test setup: a stand-in Linq line (texts sent are recorded, never
sent; a webhook is signed with a test secret and checked for real), a
stand-in model (its replies set by each test, never OpenRouter), a helper that
links the owner's phone through the settings routes, as the owner would, and
helpers that build and post a text, a reaction or a tool call.
"""

import base64
import json
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone

import pytest
from conftest import OWNER_HEADERS
from fastapi.testclient import TestClient
from sqlmodel import Session, delete
from standardwebhooks import Webhook

from app.database import engine
from app.features.texting import conversation, phone_linking
from app.features.texting.models import HeldAction, PhoneLink, TextMessage
from app.integrations import linq_client
from app.main import app

SECRET = "whsec_" + base64.b64encode(b"a test secret of thirty-two bytes!").decode()
OWNER_PHONE = "+15551234567"
STUDIO_LINE = "+15550000000"


@pytest.fixture
def sent_texts(monkeypatch) -> list[tuple[str, str]]:
    """Texting on, with every text the studio sends kept here as (to, text) instead of sent; the
    nth text sent gets the message id "sent_<n>"."""
    sent: list[tuple[str, str]] = []
    fake_settings = replace(
        linq_client.settings, linq_api_key="test-key", linq_phone_number=STUDIO_LINE, linq_webhook_secret=SECRET
    )
    monkeypatch.setattr(linq_client, "settings", fake_settings)
    monkeypatch.setattr(phone_linking, "settings", fake_settings)

    def send_text(to: str, text: str, chat_id: str = "") -> linq_client.SentText:
        sent.append((to, text))
        return linq_client.SentText(chat_id=chat_id or "chat_1", message_id=f"sent_{len(sent)}")

    monkeypatch.setattr(linq_client, "send_text", send_text)
    monkeypatch.setattr(linq_client, "show_typing", lambda chat_id: None)
    with Session(engine) as db:
        db.exec(delete(TextMessage))  # type: ignore[call-overload]
        db.exec(delete(PhoneLink))  # type: ignore[call-overload]
        db.exec(delete(HeldAction))  # type: ignore[call-overload]
        db.commit()
    return sent


def link_owner_phone(sent: list[tuple[str, str]]) -> None:
    """Link OWNER_PHONE as the owner would: ask for a code, then type back the one texted."""
    client = TestClient(app)
    client.post("/api/texting/link", json={"phone": OWNER_PHONE}, headers=OWNER_HEADERS)
    code = next(word.rstrip(".") for word in sent[-1][1].split() if word.rstrip(".").isdigit())
    response = client.post("/api/texting/link/confirm", json={"code": code}, headers=OWNER_HEADERS)
    assert response.json()["state"] == "linked", response.text


def text_message(words: str = "", handle: str = OWNER_PHONE, message_id: str = "m1", **extra) -> dict:
    parts = [{"type": "text", "value": words}] if words else []
    data = {"id": message_id, "direction": "inbound", "chat": {"id": "chat_1", "is_group": False},
            "sender_handle": {"handle": handle}, "parts": parts + extra.pop("more_parts", [])}
    return {"event_type": "message.received", "event_id": f"e_{message_id}", "data": data | extra}


def post_webhook(payload: dict, secret: str = SECRET):
    body = json.dumps(payload)
    when = datetime.now(timezone.utc)
    headers = {"webhook-id": payload.get("event_id", "e"), "webhook-timestamp": str(int(when.timestamp())),
               "webhook-signature": Webhook(secret).sign(payload.get("event_id", "e"), when, body)}
    return TestClient(app).post("/api/texting/webhook", content=body, headers=headers)


@dataclass
class StandInModel:
    # What it answers, turn by turn ("ok" once they run out), and the messages it was shown each turn.
    replies: list[dict] = field(default_factory=list)
    shown: list[list[dict]] = field(default_factory=list)


@pytest.fixture
def model(monkeypatch) -> StandInModel:
    stand_in = StandInModel()

    def ask(messages, tools, model_id):
        stand_in.shown.append([dict(message) for message in messages])
        return stand_in.replies.pop(0) if stand_in.replies else {"content": "ok"}

    monkeypatch.setattr(conversation, "openrouter_is_configured", lambda: True)
    monkeypatch.setattr(conversation, "ask_llm_with_tools", ask)
    return stand_in


def tool_call(name: str, **arguments) -> dict:
    return {"content": "", "tool_calls": [{"id": "call_1", "type": "function",
                                            "function": {"name": name, "arguments": json.dumps(arguments)}}]}


def reaction(message_id: str, kind: str = "like", handle: str = OWNER_PHONE, emoji: str = "") -> dict:
    data = {"is_from_me": False, "reaction_type": kind, "custom_emoji": emoji or None, "chat_id": "chat_1",
            "from_handle": {"handle": handle}, "message_id": message_id}
    return {"event_type": "reaction.added", "event_id": f"r_{message_id}_{kind}", "data": data}
