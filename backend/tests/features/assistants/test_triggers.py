"""
Tests for assistant triggers: the owner adds, lists, changes and removes an
assistant's triggers; a schedule needs days and a time; only the owner sees
them; and they go with their assistant.
"""

import uuid

from conftest import OWNER_HEADERS, SCOUT_HEADERS


def _assistant(client) -> str:
    name = f"t-{uuid.uuid4().hex[:8]}"
    client.post("/api/assistants", json={"name": name}, headers=OWNER_HEADERS)
    return name


def test_the_owner_keeps_an_assistants_triggers(client):
    name = _assistant(client)
    url = f"/api/assistants/{name}/triggers"
    added = client.post(url, json={"kind": "mention", "from_authors": ["Owner"], "instructions": " reply "}, headers=OWNER_HEADERS).json()
    assert added["from_authors"] == ["owner"] and added["instructions"] == "reply" and added["active"]

    changed = client.patch(f"{url}/{added['id']}", json={"active": False, "boards": ["os"]}, headers=OWNER_HEADERS).json()
    assert not changed["active"] and changed["boards"] == ["os"] and changed["kind"] == "mention"
    assert [one["id"] for one in client.get(url, headers=OWNER_HEADERS).json()] == [added["id"]]

    assert client.delete(f"{url}/{added['id']}", headers=OWNER_HEADERS).status_code == 204
    assert client.get(url, headers=OWNER_HEADERS).json() == []


def test_a_schedule_needs_days_and_a_time(client):
    url = f"/api/assistants/{_assistant(client)}/triggers"
    assert client.post(url, json={"kind": "schedule"}, headers=OWNER_HEADERS).status_code == 422
    assert client.post(url, json={"kind": "schedule", "days": [0], "time": "25:00"}, headers=OWNER_HEADERS).status_code == 422
    ok = client.post(url, json={"kind": "schedule", "days": [4, 0, 0], "time": "09:30"}, headers=OWNER_HEADERS).json()
    assert ok["days"] == [0, 4]


def test_only_the_owner_and_they_go_with_their_assistant(client):
    name = _assistant(client)
    url = f"/api/assistants/{name}/triggers"
    client.post(url, json={"kind": "entry"}, headers=OWNER_HEADERS)
    assert client.get(url, headers=SCOUT_HEADERS).status_code == 401
    assert "triggers:" in client.get("/api/assistants/export", headers=OWNER_HEADERS).text

    client.delete(f"/api/assistants/{name}", headers=OWNER_HEADERS)
    assert client.get(url, headers=OWNER_HEADERS).status_code == 404
