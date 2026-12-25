"""
Tests for phone linking: only the owner sees and changes the link; with no
Linq line it can't start; a code is texted and links the phone only when typed
back right, in time and within the tries allowed; unlinking forgets it; and
numbers are read into one form; a phone in use stays linked until a new
number's code comes back, and cancelling a code leaves it; without a webhook
secret texting is off; a number too short gets plain words.
"""

from datetime import datetime, timedelta, timezone

import pytest
from conftest import OWNER_HEADERS, SCOUT_HEADERS
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.database import engine
from app.features.texting import phone_linking
from app.features.texting.models import PENDING_PHONE, PhoneLink
from app.main import app

from .conftest import OWNER_PHONE, STUDIO_LINE, link_owner_phone

client = TestClient(app)


def _code(sent) -> str:
    return next(word.rstrip(".") for word in sent[-1][1].split() if word.rstrip(".").isdigit())


def test_only_the_owner_sees_and_changes_the_link(sent_texts):
    assert client.get("/api/texting/link").status_code == 401
    assert client.get("/api/texting/link", headers=SCOUT_HEADERS).status_code == 401
    assert client.post("/api/texting/link", json={"phone": OWNER_PHONE}, headers=SCOUT_HEADERS).status_code == 401
    assert client.delete("/api/texting/link", headers=SCOUT_HEADERS).status_code == 401
    seen = client.get("/api/texting/link", headers=OWNER_HEADERS).json()
    assert seen == {"texting_on": True, "studio_number": STUDIO_LINE, "state": "none", "phone": "", "linked_at": None}


def test_without_a_linq_line_nothing_can_be_linked():
    # No sent_texts fixture: the test settings have no Linq key.
    assert client.get("/api/texting/link", headers=OWNER_HEADERS).json()["texting_on"] is False
    assert client.post("/api/texting/link", json={"phone": OWNER_PHONE}, headers=OWNER_HEADERS).status_code == 409


def test_the_code_texted_links_the_phone(sent_texts):
    started = client.post("/api/texting/link", json={"phone": "(555) 123-4567"}, headers=OWNER_HEADERS).json()
    assert started["state"] == "waiting" and started["phone"] == OWNER_PHONE
    assert sent_texts[-1][0] == OWNER_PHONE and len(_code(sent_texts)) == 6
    wrong = client.post("/api/texting/link/confirm", json={"code": "000000" if _code(sent_texts) != "000000" else "111111"},
                        headers=OWNER_HEADERS)
    assert wrong.status_code == 400
    code = _code(sent_texts)
    linked = client.post("/api/texting/link/confirm", json={"code": code}, headers=OWNER_HEADERS).json()
    assert linked["state"] == "linked" and linked["linked_at"]
    assert "linked" in sent_texts[-1][1]
    # The code is used up.
    assert client.post("/api/texting/link/confirm", json={"code": code}, headers=OWNER_HEADERS).status_code == 400


def test_a_code_runs_out_and_allows_only_a_few_tries(sent_texts):
    client.post("/api/texting/link", json={"phone": OWNER_PHONE}, headers=OWNER_HEADERS)
    code = _code(sent_texts)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(phone_linking.CODE_TRIES):
        client.post("/api/texting/link/confirm", json={"code": wrong}, headers=OWNER_HEADERS)
    assert client.post("/api/texting/link/confirm", json={"code": code}, headers=OWNER_HEADERS).status_code == 400

    client.post("/api/texting/link", json={"phone": OWNER_PHONE}, headers=OWNER_HEADERS)
    with Session(engine) as db:
        link = db.get(PhoneLink, PENDING_PHONE)
        link.code_sent_at = datetime.now(timezone.utc) - timedelta(minutes=phone_linking.CODE_MINUTES + 1)
        db.add(link)
        db.commit()
    assert client.post("/api/texting/link/confirm", json={"code": _code(sent_texts)}, headers=OWNER_HEADERS).status_code == 400


def test_unlinking_forgets_the_phone(sent_texts):
    link_owner_phone(sent_texts)
    gone = client.delete("/api/texting/link", headers=OWNER_HEADERS).json()
    assert gone["state"] == "none" and gone["phone"] == ""


@pytest.mark.parametrize(
    "typed, expected",
    [("+1 (555) 123-4567", "+15551234567"), ("555.123.4567", "+15551234567"), ("+44 20 7946 0958", "+442079460958")],
)
def test_numbers_are_read_into_one_form(typed, expected):
    assert phone_linking.normalize_phone(typed) == expected


@pytest.mark.parametrize("typed", ["hello", "123", "+0123456789", "+1234567890123456"])
def test_what_isnt_a_number_is_refused(typed):
    with pytest.raises(phone_linking.BadPhoneNumberError):
        phone_linking.normalize_phone(typed)


def test_the_phone_in_use_stays_until_a_new_code_comes_back(sent_texts):
    link_owner_phone(sent_texts)
    other = "+15557654321"
    waiting = client.post("/api/texting/link", json={"phone": other}, headers=OWNER_HEADERS).json()
    assert waiting["state"] == "waiting" and waiting["phone"] == other
    with Session(engine) as db:
        assert phone_linking.linked_phone(db).phone == OWNER_PHONE
    # Cancelling the code leaves the phone in use as it was.
    kept = client.delete("/api/texting/link", headers=OWNER_HEADERS).json()
    assert kept["state"] == "linked" and kept["phone"] == OWNER_PHONE
    client.post("/api/texting/link", json={"phone": other}, headers=OWNER_HEADERS)
    moved = client.post("/api/texting/link/confirm", json={"code": _code([text for text in sent_texts if text[0] == other])},
                        headers=OWNER_HEADERS).json()
    assert moved["state"] == "linked" and moved["phone"] == other


def test_without_a_webhook_secret_texting_is_off(sent_texts, monkeypatch):
    from dataclasses import replace

    from app.integrations import linq_client

    monkeypatch.setattr(linq_client, "settings", replace(linq_client.settings, linq_webhook_secret=""))
    assert client.get("/api/texting/link", headers=OWNER_HEADERS).json()["texting_on"] is False
    refused = client.post("/api/texting/link", json={"phone": OWNER_PHONE}, headers=OWNER_HEADERS)
    assert refused.status_code == 409 and "LINQ_WEBHOOK_SECRET" in refused.json()["detail"]


def test_a_number_too_short_gets_plain_words(sent_texts):
    refused = client.post("/api/texting/link", json={"phone": "555"}, headers=OWNER_HEADERS)
    assert refused.status_code == 422 and refused.json()["detail"] == "'555' isn't a phone number (try +15551234567)"
