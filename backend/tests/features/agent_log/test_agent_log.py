"""
Tests for the agent log: an agent writes lines about boards it's on and
anyone can read them, newest first and narrowed by agent, board, type or
words in the text; a line addresses teammates by @name (read back as each
agent's inbox) and a reply goes back to who asked; agents can't write about boards they're not on (nor
about an entry on one), visitors and the owner can't write at all, and a
line may name an entry.
(Setting a status through the agent server is tested in
tests/agent_server/test_agent_tools.py.)
"""

import uuid

from conftest import AGENT_BOARD, ARCHIVIST_HEADERS, OWNER_HEADERS, SCOUT_HEADERS


def _write(client, headers, **line) -> dict:
    body = {"board": AGENT_BOARD, "type": "plan", "text": f"look into {uuid.uuid4().hex}", **line}
    return client.post("/api/agent-log", json=body, headers=headers)


def test_an_agent_writes_and_anyone_reads(client):
    first = _write(client, SCOUT_HEADERS).json()
    second = _write(client, ARCHIVIST_HEADERS, type="finding").json()

    newest = client.get("/api/agent-log").json()
    assert [line["id"] for line in newest[:2]] == [second["id"], first["id"]]
    only_scout = client.get("/api/agent-log?agent=scout").json()
    assert all(line["agent"] == "scout" for line in only_scout)
    assert client.get(f"/api/agent-log?board={AGENT_BOARD}").json()[0]["id"] == second["id"]


def test_only_agents_write_and_only_on_their_boards(client):
    slug = f"b-{uuid.uuid4().hex[:8]}"
    client.post("/api/boards", json={"slug": slug, "name": slug}, headers=OWNER_HEADERS)
    assert _write(client, SCOUT_HEADERS, board=slug).status_code == 403
    assert _write(client, {}).status_code == 403
    assert _write(client, OWNER_HEADERS).status_code == 403


def test_a_line_can_name_an_entry(client):
    entry = {"board": AGENT_BOARD, "title": f"t {uuid.uuid4().hex}", "description": "why"}
    entry_id = client.post("/api/entries", json=entry, headers=SCOUT_HEADERS).json()["id"]
    line = _write(client, SCOUT_HEADERS, type="finding", entry_id=entry_id).json()
    assert line["entry_title"] == entry["title"]
    assert _write(client, SCOUT_HEADERS, entry_id="missing").status_code == 403



def test_the_log_narrows_by_type_and_words(client):
    word = uuid.uuid4().hex[:10]
    _write(client, SCOUT_HEADERS, type="question", text=f"Should {word.upper()} go here?")
    _write(client, SCOUT_HEADERS, type="plan", text=f"Look into {word}")

    questions = client.get(f"/api/agent-log?type=question&q={word}").json()
    assert [line["type"] for line in questions] == ["question"]
    assert len(client.get(f"/api/agent-log?q={word}").json()) == 2
    assert client.get("/api/agent-log?type=nonsense").status_code == 422


def test_a_line_about_an_entry_is_about_its_board_too(client):
    slug = f"b-{uuid.uuid4().hex[:8]}"
    client.post("/api/boards", json={"slug": slug, "name": slug}, headers=OWNER_HEADERS)
    elsewhere = {"board": slug, "title": f"t {uuid.uuid4().hex}", "visibility": "public"}
    entry_id = client.post("/api/entries", json=elsewhere, headers=OWNER_HEADERS).json()["id"]

    assert _write(client, SCOUT_HEADERS, board=None, entry_id=entry_id).status_code == 403
    assert _write(client, SCOUT_HEADERS, entry_id=entry_id).status_code == 403


def test_a_line_addresses_teammates_and_they_read_their_inbox(client):
    asked = _write(client, SCOUT_HEADERS, type="question", text=f"@archivist when was this made? {uuid.uuid4().hex}").json()
    assert asked["mentions"] == ["archivist"]

    inbox = client.get("/api/agent-log?mentioning=archivist").json()
    assert asked["id"] in [line["id"] for line in inbox]
    assert all("archivist" in line["mentions"] for line in inbox)
    assert asked["id"] not in [line["id"] for line in client.get("/api/agent-log?mentioning=scout").json()]


def test_a_reply_goes_back_to_who_asked(client):
    asked = _write(client, SCOUT_HEADERS, type="question", text=f"@archivist which year {uuid.uuid4().hex}").json()
    answer = _write(client, ARCHIVIST_HEADERS, type="finding", text="1964", reply_to=asked["id"]).json()
    assert answer["reply_to"] == asked["id"] and answer["mentions"] == ["scout"]

    thread = client.get(f"/api/agent-log?reply_to={asked['id']}").json()
    assert [line["id"] for line in thread] == [answer["id"]]
    assert client.get("/api/agent-log", params={"q": asked["text"]}).json()[0]["replies"] == 1
    assert _write(client, ARCHIVIST_HEADERS, reply_to="no-such-line").status_code == 403
