"""
Tests for texting the studio, from Linq's webhook to the answer texted back,
with a stand-in model (tests never call OpenRouter): an unsigned webhook is
refused; a text from the linked phone is answered, and the model's tools act
as the owner (here, adding an entry); a stranger, a group chat, a phone not
yet confirmed and a text delivered twice get nothing, even when the second
comes while the first is still being answered; unlinking stops a text being
answered at once; a voice memo is written down first, a photo or an iPhone
video is stored and handed on, and a HEIC photo or a recording the voice model
can't hear is explained instead; a body that isn't UTF-8 is refused like any
unsigned one; earlier texts are remembered.
"""

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select
from standardwebhooks import Webhook

from app.database import engine
from app.features.entries.models import Entry
from app.features.texting import conversation, message_parts, phone_linking, service
from app.features.texting.models import TextMessage
from app.integrations import linq_client
from app.main import app

from .conftest import OWNER_PHONE, SECRET, link_owner_phone

client = TestClient(app)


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
    return client.post("/api/texting/webhook", content=body, headers=headers)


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


def test_an_unsigned_webhook_is_refused(sent_texts):
    body = json.dumps(text_message("hi"))
    assert client.post("/api/texting/webhook", content=body).status_code == 401
    other = "whsec_" + "b3RoZXIgc2VjcmV0IG9mIHRoaXJ0eS10d28gYnl0ZXMhIQ=="
    assert post_webhook(text_message("hi"), secret=other).status_code == 401


def test_the_owners_text_is_answered_and_its_tools_act_as_the_owner(sent_texts, model):
    link_owner_phone(sent_texts)
    model.replies.extend([
        tool_call("add_entry", title="Kiln notes", description="Cone 6 firing went well.", tags=["ceramics"]),
        {"content": "Added Kiln notes to home."},
    ])
    assert post_webhook(text_message("add a note: cone 6 firing went well")).json() == {"done": "answering"}
    assert sent_texts[-1] == (OWNER_PHONE, "Added Kiln notes to home.")
    with Session(engine) as db:
        entry = db.exec(select(Entry).where(Entry.title == "Kiln notes")).one()
    assert entry.board == "home" and entry.visibility == "private" and entry.added_by == "owner"
    tool_answer = model.shown[-1][-1]
    assert tool_answer["role"] == "tool" and entry.id in tool_answer["content"]


def test_strangers_groups_and_repeats_get_nothing(sent_texts, model):
    assert post_webhook(text_message("hi")).json()["done"].startswith("ignored")  # nothing linked yet
    link_owner_phone(sent_texts)
    texts_before = len(sent_texts)
    assert post_webhook(text_message("hi", handle="+15559999999")).json()["done"].startswith("ignored")
    group = text_message("hi", message_id="m2", chat={"id": "chat_2", "is_group": True})
    assert post_webhook(group).json()["done"].startswith("ignored")
    assert post_webhook(text_message("hi", message_id="m3")).json()["done"] == "answering"
    assert post_webhook(text_message("hi", message_id="m3")).json()["done"] == "ignored: already answered"
    assert len(sent_texts) == texts_before + 1


def test_a_phone_waiting_for_its_code_isnt_answered(sent_texts, model):
    client.post("/api/texting/link", json={"phone": OWNER_PHONE}, headers={"Authorization": "Bearer test-owner-token"})
    assert post_webhook(text_message("hi")).json()["done"] == "ignored: not the owner's linked phone"


def test_a_voice_memo_is_written_down_and_a_photo_handed_on(sent_texts, model, monkeypatch):
    link_owner_phone(sent_texts)
    monkeypatch.setattr(linq_client, "fetch_attachment", lambda url: b"bytes of " + url.encode())
    monkeypatch.setattr(message_parts, "openrouter_is_configured", lambda: True)
    monkeypatch.setattr(message_parts, "ask_llm_about_audio", lambda *args: "add this glaze test to ceramics")
    memo = {"type": "media", "filename": "Audio Message.m4a", "mime_type": "audio/x-m4a", "url": "https://linq.test/a"}
    photo = {"type": "media", "filename": "IMG_1.jpeg", "mime_type": "image/jpeg", "url": "https://linq.test/p"}
    post_webhook(text_message(more_parts=[memo, photo]))
    said = model.shown[-1][-1]["content"]
    assert "(voice memo) add this glaze test to ceramics" in said
    assert "Sent with it (use as media_urls): " in said and ".jpeg" in said


def test_earlier_texts_are_remembered(sent_texts, model):
    link_owner_phone(sent_texts)
    model.replies.append({"content": "Which board?"})
    post_webhook(text_message("add my sourdough notes", message_id="m1"))
    post_webhook(text_message("bread", message_id="m2"))
    seen = [(message["role"], message["content"]) for message in model.shown[-1][1:]]
    assert seen == [("user", "add my sourdough notes"), ("assistant", "Which board?"), ("user", "bread")]


def test_a_repeat_while_the_first_is_still_being_answered_gets_nothing(sent_texts, model, monkeypatch):
    link_owner_phone(sent_texts)
    started: list[str] = []
    # The first delivery's answer hasn't begun when the second arrives (a slow download, a cold start).
    monkeypatch.setattr(service, "_answer", lambda phone, chat_id, parts, text_id: started.append(text_id))
    assert post_webhook(text_message("add a note", message_id="slow")).json()["done"] == "answering"
    assert post_webhook(text_message("add a note", message_id="slow")).json()["done"] == "ignored: already answered"
    assert len(started) == 1


def test_unlinking_stops_a_text_being_answered(sent_texts, model, monkeypatch):
    link_owner_phone(sent_texts)
    texts_before = len(sent_texts)

    def unlink_then_ask_for_a_tool(messages, tools, model_id):
        with Session(engine) as db:
            phone_linking.unlink(db)
        return tool_call("add_entry", title="Added after unlinking", description="x")

    monkeypatch.setattr(conversation, "ask_llm_with_tools", unlink_then_ask_for_a_tool)
    post_webhook(text_message("add a note"))
    with Session(engine) as db:
        assert db.exec(select(Entry).where(Entry.title == "Added after unlinking")).first() is None
        assert db.exec(select(TextMessage)).all() == []
    assert len(sent_texts) == texts_before


def test_a_text_claimed_before_unlinking_is_dropped(sent_texts, model):
    link_owner_phone(sent_texts)
    with Session(engine) as db:
        text_id = service._claim(db, OWNER_PHONE, "m9")
        phone_linking.unlink(db)
    texts_before = len(sent_texts)
    conversation.answer_text(OWNER_PHONE, "chat_1", [{"type": "text", "value": "hi"}], text_id)
    assert len(sent_texts) == texts_before and model.shown == []


def test_iphone_media_is_kept_or_explained(sent_texts, model, monkeypatch):
    link_owner_phone(sent_texts)
    monkeypatch.setattr(linq_client, "fetch_attachment", lambda url: b"bytes")
    heard: list[str] = []
    monkeypatch.setattr(message_parts, "openrouter_is_configured", lambda: True)
    monkeypatch.setattr(message_parts, "ask_llm_about_audio", lambda system, user, audio, fmt, model_id: heard.append(fmt) or "hi")
    parts = [
        {"type": "media", "filename": "IMG_2.MOV", "mime_type": "video/quicktime", "url": "https://linq.test/v"},
        {"type": "media", "filename": "IMG_1.HEIC", "mime_type": "image/heic", "url": "https://linq.test/h"},
        {"type": "media", "filename": "Audio Message.caf", "mime_type": "audio/x-caf", "url": "https://linq.test/c"},
        {"type": "media", "filename": "Audio Message.m4a", "mime_type": "audio/x-m4a", "url": "https://linq.test/a"},
    ]
    post_webhook(text_message(more_parts=parts))
    said = model.shown[-1][-1]["content"]
    assert "Sent with it (use as media_urls): " in said and ".mov" in said
    assert "a HEIC photo (IMG_1.HEIC)" in said and "Most Compatible" in said
    assert "can't hear (Audio Message.caf)" in said
    assert heard == ["m4a"]


def test_a_body_that_isnt_utf8_is_refused(sent_texts):
    assert client.post("/api/texting/webhook", content=b"\xff\xfe not text").status_code == 401
