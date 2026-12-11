"""
Tests for deleting a board: only the owner deletes one, never home; its
entries move home by default or are deleted with it when asked, and a trigger
watching only that board is turned off rather than widened.
"""

import uuid

from conftest import OWNER_HEADERS, SCOUT_HEADERS


def _board_with_an_entry(client, assistants: list[str] | None = None) -> tuple[str, str]:
    slug = f"b-{uuid.uuid4().hex[:8]}"
    body = {"slug": slug, "name": slug, "assistants": assistants or []}
    assert client.post("/api/boards", json=body, headers=OWNER_HEADERS).status_code == 200
    entry = client.post("/api/entries", json={"title": "x", "board": slug, "tags": ["t"]}, headers=OWNER_HEADERS)
    return slug, entry.json()["id"]


def test_only_the_owner_deletes_a_board(client):
    slug, _ = _board_with_an_entry(client)
    assert client.delete(f"/api/boards/{slug}", headers=SCOUT_HEADERS).status_code == 401
    assert client.get(f"/api/boards/{slug}").status_code == 200


def test_home_cannot_be_deleted(client):
    assert client.delete("/api/boards/home", headers=OWNER_HEADERS).status_code == 409


def test_a_deleted_boards_entries_move_home(client):
    slug, entry_id = _board_with_an_entry(client)
    assert client.delete(f"/api/boards/{slug}", headers=OWNER_HEADERS).status_code == 204
    assert client.get(f"/api/boards/{slug}").status_code == 404
    assert client.get(f"/api/entries/{entry_id}", headers=OWNER_HEADERS).json()["board"] == "home"


def test_a_deleted_boards_entries_can_go_with_it(client):
    slug, entry_id = _board_with_an_entry(client)
    client.post("/api/comments", json={"entry_id": entry_id, "kind": "comment", "text": "hi"}, headers=OWNER_HEADERS)
    response = client.delete(f"/api/boards/{slug}", params={"entries": "delete"}, headers=OWNER_HEADERS)
    assert response.status_code == 204
    assert client.get(f"/api/entries/{entry_id}", headers=OWNER_HEADERS).status_code == 404
    assert client.get("/api/comments", params={"entry": entry_id}, headers=OWNER_HEADERS).json() == []


def test_a_trigger_watching_only_that_board_is_turned_off(client):
    name = f"d-{uuid.uuid4().hex[:8]}"
    client.post("/api/assistants", json={"name": name}, headers=OWNER_HEADERS)
    slug, _ = _board_with_an_entry(client, assistants=[name])
    trigger = client.post(
        f"/api/assistants/{name}/triggers", json={"kind": "mention", "boards": [slug]}, headers=OWNER_HEADERS
    )
    assert trigger.status_code == 200, trigger.text

    client.delete(f"/api/boards/{slug}", headers=OWNER_HEADERS)
    [kept] = client.get(f"/api/assistants/{name}/triggers", headers=OWNER_HEADERS).json()
    assert (kept["boards"], kept["active"]) == ([], False)
