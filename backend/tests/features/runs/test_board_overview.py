"""
Tests for the board overview: a run's prompt opens on what its board holds (the
brief, pinned entries with why they're there, the newest titles, tags, other
runs at work, questions waiting on the owner), and nothing of a board it
isn't on; a long board is cut, saying so; and a run on several boards gets a
shorter one of each. An empty board is no trouble.
"""

import uuid

from conftest import OWNER_HEADERS


def _board(client, **fields) -> str:
    slug = f"b-{uuid.uuid4().hex[:8]}"
    client.post("/api/boards", json={"slug": slug, "name": slug, **fields}, headers=OWNER_HEADERS)
    return slug


def _assistant(client, *boards) -> str:
    name = f"a-{uuid.uuid4().hex[:6]}"
    assert client.post("/api/assistants", json={"name": name, "boards": list(boards)}, headers=OWNER_HEADERS).status_code == 200
    return name


def _start(client, name, boards) -> dict:
    return client.post("/api/runs", json={"assistant": name, "boards": boards}, headers=OWNER_HEADERS).json()


def _entry(client, board, title, headers=OWNER_HEADERS, **fields):
    return client.post("/api/entries", json={"board": board, "title": title, "tags": ["rye"], **fields}, headers=headers).json()


def test_a_run_starts_out_seeing_its_board(client):
    board, other = _board(client, description="Loaves worth baking twice."), _board(client)
    name, mate = _assistant(client, board), _assistant(client, board)
    _entry(client, board, "The good one", pinned=True, description="This is the crumb I want.")
    plain = _entry(client, board, "A plain loaf", description="Not shown here.")
    _entry(client, other, "Somewhere else")
    at_work = {"Authorization": f"Bearer {_start(client, mate, ['*'])['token']}"}
    run_id = client.get("/api/runs?assistant=" + mate, headers=OWNER_HEADERS).json()[0]["id"]
    client.post(f"/api/runs/{run_id}/status", json={"text": "timing the proof"}, headers=at_work)
    client.post("/api/comments", json={"entry_id": plain["id"], "kind": "question", "text": "Which flour?"}, headers=at_work)

    prompt = _start(client, name, [board])["prompt"]
    assert f"## {board} (2 entries)\nLoaves worth baking twice." in prompt
    assert "The good one" in prompt and "This is the crumb I want." in prompt
    assert "A plain loaf" in prompt and "Not shown here." not in prompt
    assert "Main tags: rye (2" in prompt and f"@{mate}: timing the proof" in prompt and "Which flour?" in prompt
    assert "Somewhere else" not in prompt


def test_a_long_board_is_cut_and_several_get_less_each(client):
    board, empty = _board(client), _board(client)
    name = _assistant(client, board, empty)
    for number in range(17):
        _entry(client, board, f"Loaf {number}.", occurred_at=f"2026-01-{number + 1:02}T00:00:00Z")
    alone = _start(client, name, [board])["prompt"]
    assert "Newest (15 of 17;" in alone and "Loaf 16." in alone and "Loaf 1." not in alone
    both = _start(client, name, ["*"])["prompt"]
    assert "Newest (6 of 17;" in both and f"## {empty} (0 entries)\n(no brief yet)" in both
