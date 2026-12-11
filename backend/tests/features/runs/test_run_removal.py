"""
Tests for deleting a run: only the owner deletes one; its plans go with it;
what it added (entries, comments) stays, unlinked from it, unless asked to go
too; a run still working is finished first, so its token stops working.
"""

import uuid

from conftest import ASSISTANT_BOARD, OWNER_HEADERS, SCOUT_HEADERS


def _run_that_added_things(client) -> tuple[str, dict, str, str]:
    """A live run of a new assistant that added an entry, commented on it and wrote a plan."""
    name = f"x-{uuid.uuid4().hex[:8]}"
    client.post("/api/assistants", json={"name": name, "boards": [ASSISTANT_BOARD]}, headers=OWNER_HEADERS)
    kit = client.post("/api/runs", json={"assistant": name, "boards": [ASSISTANT_BOARD]}, headers=OWNER_HEADERS).json()
    bearer = {"Authorization": f"Bearer {kit['token']}"}
    entry = client.post("/api/entries", json={"board": ASSISTANT_BOARD, "title": f"t {uuid.uuid4().hex}"}, headers=bearer)
    comment = client.post(
        "/api/comments", json={"entry_id": entry.json()["id"], "kind": "finding", "text": "x"}, headers=bearer
    )
    client.post("/api/runs/plans", json={"text": "a plan"}, headers=bearer)
    return kit["run"]["id"], bearer, entry.json()["id"], comment.json()["id"]


def test_only_the_owner_deletes_a_run(client):
    run_id, *_ = _run_that_added_things(client)
    assert client.delete(f"/api/runs/{run_id}", headers=SCOUT_HEADERS).status_code == 401
    assert client.get(f"/api/runs/{run_id}", headers=OWNER_HEADERS).status_code == 200


def test_deleting_a_run_keeps_what_it_added_and_ends_its_token(client):
    run_id, bearer, entry_id, comment_id = _run_that_added_things(client)
    assert client.delete(f"/api/runs/{run_id}", headers=OWNER_HEADERS).status_code == 204

    assert client.get(f"/api/runs/{run_id}", headers=OWNER_HEADERS).status_code == 404
    assert client.get(f"/api/runs/notes?run={run_id}", headers=OWNER_HEADERS).json() == []
    assert client.get(f"/api/entries/{entry_id}", headers=OWNER_HEADERS).status_code == 200
    comments = client.get("/api/comments", params={"entry": entry_id}, headers=OWNER_HEADERS).json()
    assert [comment["id"] for comment in comments] == [comment_id]
    assert client.post("/api/entries", json={"board": ASSISTANT_BOARD, "title": "again"}, headers=bearer).status_code == 401


def test_deleting_a_run_can_take_what_it_added(client):
    run_id, _, entry_id, _ = _run_that_added_things(client)
    response = client.delete(f"/api/runs/{run_id}", params={"with_what_it_added": True}, headers=OWNER_HEADERS)
    assert response.status_code == 204
    assert client.get(f"/api/entries/{entry_id}", headers=OWNER_HEADERS).status_code == 404
    assert client.get("/api/comments", params={"entry": entry_id}, headers=OWNER_HEADERS).json() == []
