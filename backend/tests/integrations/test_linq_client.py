"""
Tests for the Linq client, through Linq's own SDK against a stand-in
transport (never the network): a first text starts a chat from the studio's
line and later ones go into it, each returning the text's own id; a failed send is a LinqError; a webhook is
read only when its Standard Webhooks signature matches the secret; and with
no key, texting is off.
"""

import base64
import json
from dataclasses import replace
from datetime import datetime, timezone

import httpx
import pytest
from standardwebhooks import Webhook

from app.integrations import linq_client

SECRET = "whsec_" + base64.b64encode(b"a test secret of thirty-two bytes!").decode()
REAL_CLIENT = linq_client.LinqAPIV3


@pytest.fixture
def linq(monkeypatch):
    """Point the SDK at the stand-in, with a key, a line and a webhook secret."""
    seen: list[httpx.Request] = []
    replies: list[httpx.Response] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return replies.pop(0) if replies else httpx.Response(404, json={"error": "no such route"})

    monkeypatch.setattr(linq_client, "settings", replace(
        linq_client.settings, linq_api_key="test-key", linq_phone_number="+15550000000", linq_webhook_secret=SECRET))
    monkeypatch.setattr(linq_client, "LinqAPIV3", lambda **options: REAL_CLIENT(
        **options, base_url="https://linq.test", http_client=httpx.Client(transport=httpx.MockTransport(handler))))
    return seen, replies


def signed(payload: dict, secret: str = SECRET) -> tuple[str, dict[str, str]]:
    body = json.dumps(payload)
    when = datetime.now(timezone.utc)
    signature = Webhook(secret).sign("msg_1", when, body)
    return body, {"webhook-id": "msg_1", "webhook-timestamp": str(int(when.timestamp())), "webhook-signature": signature}


def test_a_first_text_starts_a_chat_and_later_ones_go_into_it(linq):
    seen, replies = linq
    replies.append(httpx.Response(200, json={"chat": {"id": "chat_1", "handles": [], "is_group": False,
                                                       "health_status": {"doc_url": "", "status": "HEALTHY", "updated_at": "2026-12-18T00:00:00Z"},
                                                       "message": {"id": "msg_1"}, "service": "iMessage"}}))
    replies.append(httpx.Response(200, json={"chat_id": "chat_1", "message": {"id": "msg_2"}}))
    assert linq_client.send_text("+15551234567", "hello") == linq_client.SentText("chat_1", "msg_1")
    assert linq_client.send_text("+15551234567", "again", "chat_1") == linq_client.SentText("chat_1", "msg_2")
    first, second = json.loads(seen[0].content), json.loads(seen[1].content)
    assert seen[0].url.path.endswith("/v3/chats") and seen[0].headers["authorization"] == "Bearer test-key"
    assert first["from"] == "+15550000000" and first["to"] == ["+15551234567"]
    assert first["message"]["parts"] == [{"type": "text", "value": "hello"}]
    assert seen[1].url.path.endswith("/v3/chats/chat_1/messages") and second["message"]["parts"][0]["value"] == "again"


def test_a_failed_send_is_a_linq_error(linq):
    _, replies = linq
    replies.append(httpx.Response(403, json={"error": "opted out"}))
    with pytest.raises(linq_client.LinqError):
        linq_client.send_text("+15551234567", "hello", "chat_1")


def test_a_webhook_is_read_only_with_a_matching_signature(linq):
    body, headers = signed({"event_type": "message.received", "data": {"id": "m1"}})
    assert linq_client.read_webhook(body, headers)["data"]["id"] == "m1"
    with pytest.raises(linq_client.WebhookNotGenuineError):
        linq_client.read_webhook(body.replace("m1", "m2"), headers)
    other = "whsec_" + base64.b64encode(b"someone else's secret, 32 bytes!").decode()
    with pytest.raises(linq_client.WebhookNotGenuineError):
        linq_client.read_webhook(*signed({"event_type": "message.received"}, other))


def test_without_a_key_texting_is_off(monkeypatch):
    monkeypatch.setattr(linq_client, "settings", replace(linq_client.settings, linq_api_key="", linq_phone_number=""))
    assert not linq_client.is_configured()
    with pytest.raises(linq_client.LinqError):
        linq_client.send_text("+15551234567", "hello")
