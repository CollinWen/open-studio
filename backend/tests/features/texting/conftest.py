"""
Texting test setup: a stand-in Linq line (texts sent are recorded, never
sent; a webhook is signed with a test secret and checked for real) and a
helper that links the owner's phone through the settings routes, as the
owner would.
"""

import base64
from dataclasses import replace

import pytest
from conftest import OWNER_HEADERS
from fastapi.testclient import TestClient
from sqlmodel import Session, delete

from app.database import engine
from app.features.texting import phone_linking
from app.features.texting.models import PhoneLink, TextMessage
from app.integrations import linq_client
from app.main import app

SECRET = "whsec_" + base64.b64encode(b"a test secret of thirty-two bytes!").decode()
OWNER_PHONE = "+15551234567"
STUDIO_LINE = "+15550000000"


@pytest.fixture
def sent_texts(monkeypatch) -> list[tuple[str, str]]:
    """Texting on, with every text the studio sends kept here as (to, text) instead of sent."""
    sent: list[tuple[str, str]] = []
    fake_settings = replace(
        linq_client.settings, linq_api_key="test-key", linq_phone_number=STUDIO_LINE, linq_webhook_secret=SECRET
    )
    monkeypatch.setattr(linq_client, "settings", fake_settings)
    monkeypatch.setattr(phone_linking, "settings", fake_settings)

    def send_text(to: str, text: str, chat_id: str = "") -> str:
        sent.append((to, text))
        return chat_id or "chat_1"

    monkeypatch.setattr(linq_client, "send_text", send_text)
    monkeypatch.setattr(linq_client, "show_typing", lambda chat_id: None)
    with Session(engine) as db:
        db.exec(delete(TextMessage))  # type: ignore[call-overload]
        db.exec(delete(PhoneLink))  # type: ignore[call-overload]
        db.commit()
    return sent


def link_owner_phone(sent: list[tuple[str, str]]) -> None:
    """Link OWNER_PHONE as the owner would: ask for a code, then type back the one texted."""
    client = TestClient(app)
    client.post("/api/texting/link", json={"phone": OWNER_PHONE}, headers=OWNER_HEADERS)
    code = next(word.rstrip(".") for word in sent[-1][1].split() if word.rstrip(".").isdigit())
    response = client.post("/api/texting/link/confirm", json={"code": code}, headers=OWNER_HEADERS)
    assert response.json()["state"] == "linked", response.text
