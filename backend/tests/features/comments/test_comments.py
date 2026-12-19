"""
Tests for comments on entries: they are private (the owner and assistants read
them, visitors don't), the owner comments anywhere, an assistant only on boards
it's signed on to, a reply must be on the same entry, a question stays open
until something replies, a list can ask for only its newest few, a question
about no entry becomes an unlisted note entry, comments go with their entry or when the owner takes one down, and a
comment addresses teammates by @name (each assistant's inbox) and a reply goes
back to who wrote what it answers.
"""

import uuid

from app.features.comments.service import PAGE_SIZE
from conftest import ASSISTANT_BOARD, ARCHIVIST_HEADERS, OWNER_HEADERS, SCOUT_HEADERS


def _entry(client, board: str = ASSISTANT_BOARD) -> dict:
    body = {"title": f"t {uuid.uuid4().hex}", "board": board, "tags": ["t"]}
    return client.post("/api/entries", json=body, headers=OWNER_HEADERS).json()


def _comment(client, headers, entry_id: str, **fields):
    return client.post("/api/comments", json={"entry_id": entry_id, "text": "hm", **fields}, headers=headers)


def test_comments_are_private(client):
    entry = _entry(client)
    assert _comment(client, SCOUT_HEADERS, entry["id"], kind="thought").status_code == 200
    assert client.get(f"/api/comments?entry={entry['id']}").status_code == 401
    assert _comment(client, {}, entry["id"]).status_code == 403
    assert len(client.get(f"/api/comments?entry={entry['id']}", headers=OWNER_HEADERS).json()) == 1


def test_assistants_comment_only_on_their_boards(client):
    home = _entry(client, "home")
    assert _comment(client, SCOUT_HEADERS, home["id"]).status_code == 403
    assert _comment(client, OWNER_HEADERS, home["id"]).status_code == 200


def test_a_question_stays_open_until_answered(client):
    entry = _entry(client)
    waiting = client.get("/api/comments/waiting-count", headers=OWNER_HEADERS).json()["count"]
    question = _comment(client, SCOUT_HEADERS, entry["id"], kind="question", text="which one?").json()
    assert question["open"] and question["author"] == "assistant:scout"
    open_ids = [c["id"] for c in client.get("/api/comments?open=true", headers=OWNER_HEADERS).json()]
    assert question["id"] in open_ids
    assert client.get("/api/comments/waiting-count", headers=OWNER_HEADERS).json()["count"] == waiting + 1

    other = _entry(client)
    assert _comment(client, OWNER_HEADERS, other["id"], reply_to=question["id"]).status_code == 403
    assert _comment(client, OWNER_HEADERS, entry["id"], reply_to=question["id"], text="this one").status_code == 200
    open_ids = [c["id"] for c in client.get("/api/comments?open=true", headers=OWNER_HEADERS).json()]
    assert question["id"] not in open_ids
    assert client.get("/api/comments/waiting-count", headers=OWNER_HEADERS).json()["count"] == waiting
    thread = client.get(f"/api/comments?entry={entry['id']}", headers=OWNER_HEADERS).json()
    asked = next(c for c in thread if c["id"] == question["id"])
    assert not asked["open"] and asked["entry_title"] == entry["title"]


def test_a_list_can_ask_for_fewer_than_a_page(client):
    entry = _entry(client)
    for number in range(4):
        _comment(client, SCOUT_HEADERS, entry["id"], kind="question", text=f"question {number}?")
    newest = client.get("/api/comments?open=true&limit=3", headers=OWNER_HEADERS).json()
    assert [c["text"] for c in newest] == ["question 3?", "question 2?", "question 1?"]
    assert client.get(f"/api/comments?limit={PAGE_SIZE + 1}", headers=OWNER_HEADERS).status_code == 422


def test_a_question_about_no_entry_becomes_one(client):
    body = {"board": ASSISTANT_BOARD, "question": "Split the board?", "details": "It's getting big."}
    asked = client.post("/api/comments/question", json=body, headers=SCOUT_HEADERS).json()
    entry = client.get(f"/api/entries/{asked['entry_id']}", headers=OWNER_HEADERS).json()
    assert (entry["title"], entry["kind"], entry["visibility"]) == ("Split the board?", "note", "unlisted")
    assert asked["kind"] == "question" and asked["open"]


def test_comments_go_with_their_entry_and_the_owner_takes_them_down(client):
    entry = _entry(client)
    first = _comment(client, OWNER_HEADERS, entry["id"]).json()
    _comment(client, SCOUT_HEADERS, entry["id"], reply_to=first["id"])
    assert client.delete(f"/api/comments/{first['id']}", headers=SCOUT_HEADERS).status_code == 401
    assert client.delete(f"/api/comments/{first['id']}", headers=OWNER_HEADERS).status_code == 204
    assert client.get(f"/api/comments?entry={entry['id']}", headers=OWNER_HEADERS).json() == []

    kept = _comment(client, OWNER_HEADERS, entry["id"]).json()
    client.delete(f"/api/entries/{entry['id']}", headers=OWNER_HEADERS)
    assert kept["id"] not in [c["id"] for c in client.get("/api/comments", headers=OWNER_HEADERS).json()]


def test_a_comment_addresses_teammates_and_a_reply_goes_back(client):
    entry = _entry(client)
    asked = _comment(client, SCOUT_HEADERS, entry["id"], kind="question", text=f"@archivist when? {uuid.uuid4().hex}").json()
    assert asked["mentions"] == ["archivist"]
    inbox = client.get("/api/comments?mentioning=archivist", headers=OWNER_HEADERS).json()
    assert asked["id"] in [c["id"] for c in inbox] and all("archivist" in c["mentions"] for c in inbox)

    answer = _comment(client, ARCHIVIST_HEADERS, entry["id"], text="1964", reply_to=asked["id"]).json()
    assert answer["mentions"] == ["scout"]
    owners = _comment(client, OWNER_HEADERS, entry["id"], text="thanks", reply_to=answer["id"]).json()
    assert owners["mentions"] == ["archivist"]


def test_the_waiting_count_counts_past_a_page_and_only_for_the_owner(client):
    entry = _entry(client)
    waiting = client.get("/api/comments/waiting-count", headers=OWNER_HEADERS).json()["count"]
    for number in range(PAGE_SIZE + 5):
        _comment(client, OWNER_HEADERS, entry["id"], kind="question", text=f"q {number}")
    assert client.get("/api/comments/waiting-count", headers=OWNER_HEADERS).json()["count"] == waiting + PAGE_SIZE + 5
    assert client.get("/api/comments/waiting-count").status_code == 401
    assert client.get("/api/comments/waiting-count", headers=SCOUT_HEADERS).status_code in (401, 403)
