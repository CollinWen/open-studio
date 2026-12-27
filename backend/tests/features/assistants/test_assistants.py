"""
Tests for assistants: only the owner adds, changes, pauses and removes assistants; a
new assistant has no token of its own (the owner issues it one, as a run), and
none is ever listed; an assistant's boards can be set in one change; a paused
assistant's tokens are treated as a visitor's, and removing an assistant takes it
off its boards and stops its tokens; its skills must be in the assistant
resources' catalog and are named in its runs, and its manifest is written
into its runs.
"""

import uuid

from conftest import ASSISTANT_BOARD, OWNER_HEADERS, SCOUT_HEADERS, issue_token


def _add_assistant(client, boards: list[str] | None = None) -> tuple[str, dict]:
    """A new assistant, and a token issued for it on all its boards."""
    name = f"a-{uuid.uuid4().hex[:8]}"
    response = client.post(
        "/api/assistants", json={"name": name, "boards": boards or [ASSISTANT_BOARD]}, headers=OWNER_HEADERS
    )
    assert response.status_code == 200, response.text
    assert "token" not in response.json()
    return name, issue_token(name)


def _entry(board: str = ASSISTANT_BOARD) -> dict:
    return {"board": board, "title": f"t {uuid.uuid4().hex}", "description": "why"}


def test_the_test_assistants_are_listed(client):
    names = {assistant["name"] for assistant in client.get("/api/assistants").json()}
    assert {"scout", "archivist"} <= names


def test_only_the_owner_adds_assistants(client):
    response = client.post("/api/assistants", json={"name": "sneaky"}, headers=SCOUT_HEADERS)
    assert response.status_code == 401


def test_a_new_assistant_writes_on_an_issued_token_and_no_token_is_listed(client):
    name, headers = _add_assistant(client)
    added = client.post("/api/entries", json=_entry(), headers=headers)
    assert added.json()["added_by"] == f"assistant:{name}"

    listed = client.get(f"/api/assistants/{name}").json()
    assert listed["boards"] == [ASSISTANT_BOARD]
    assert "token" not in listed and "token_hash" not in listed
    assert listed["last_seen_at"] is not None


def test_an_assistants_boards_are_set_in_one_change(client):
    client.post("/api/boards", json={"slug": "second", "name": "Second"}, headers=OWNER_HEADERS)
    name, _ = _add_assistant(client)
    changed = client.patch(f"/api/assistants/{name}", json={"boards": ["second"]}, headers=OWNER_HEADERS)
    assert changed.json()["boards"] == ["second"]
    assert name not in client.get(f"/api/boards/{ASSISTANT_BOARD}").json()["assistants"]


def test_a_paused_assistant_cannot_write(client):
    name, headers = _add_assistant(client)
    client.patch(f"/api/assistants/{name}", json={"active": False}, headers=OWNER_HEADERS)
    assert client.post("/api/entries", json=_entry(), headers=headers).status_code == 401


def test_removing_an_assistant_takes_it_off_its_boards(client):
    name, headers = _add_assistant(client)
    assert client.delete(f"/api/assistants/{name}", headers=OWNER_HEADERS).status_code == 204
    assert client.get(f"/api/assistants/{name}").status_code == 404
    assert name not in client.get(f"/api/boards/{ASSISTANT_BOARD}").json()["assistants"]
    assert client.post("/api/entries", json=_entry(), headers=headers).status_code == 401


def test_an_assistants_skills_are_kept_and_named_in_its_runs(client):
    name = f"a-{uuid.uuid4().hex[:8]}"
    body = {"name": name, "boards": [ASSISTANT_BOARD], "skills": ["gathering-sources", "building"]}
    assert client.post("/api/assistants", json=body, headers=OWNER_HEADERS).json()["skills"] == body["skills"]
    unknown = {"name": "x-bad", "skills": ["exa-search"]}
    assert client.post("/api/assistants", json=unknown, headers=OWNER_HEADERS).status_code == 422
    kit = client.post("/api/runs", json={"assistant": name, "boards": ["*"]}, headers=OWNER_HEADERS).json()
    assert "open-studio, studio-collaborator, reporting-run-status, navigating-boards, standard-technical-english, self-learning, gathering-sources, building" in kit["prompt"]


def test_an_assistants_skills_must_be_in_the_assistant_resources(client):
    name = f"a-{uuid.uuid4().hex[:8]}"
    refused = client.post("/api/assistants", json={"name": name, "skills": ["building", "no-such-skill"]}, headers=OWNER_HEADERS)
    assert refused.status_code == 422
    assert "no-such-skill" in refused.json()["detail"] and "building" not in refused.json()["detail"]
    client.post("/api/assistants", json={"name": name}, headers=OWNER_HEADERS)
    assert client.patch(f"/api/assistants/{name}", json={"skills": ["no-such-skill"]}, headers=OWNER_HEADERS).status_code == 422
    assert client.patch(f"/api/assistants/{name}", json={"skills": ["building"]}, headers=OWNER_HEADERS).json()["skills"] == ["building"]


def test_an_assistants_manifest_is_kept_and_written_into_its_runs(client):
    name = f"a-{uuid.uuid4().hex[:8]}"
    manifest = "Objective: find the sources behind each bread entry.\nUse the web only for primary sources."
    body = {"name": name, "boards": [ASSISTANT_BOARD], "manifest": manifest}
    assert client.post("/api/assistants", json=body, headers=OWNER_HEADERS).json()["manifest"] == manifest
    kit = client.post("/api/runs", json={"assistant": name, "boards": ["*"]}, headers=OWNER_HEADERS).json()
    assert manifest in kit["prompt"]
    changed = client.patch(f"/api/assistants/{name}", json={"manifest": "Tidy descriptions."}, headers=OWNER_HEADERS)
    assert changed.json()["manifest"] == "Tidy descriptions."


def test_an_assistant_has_an_id_and_a_new_assistant_of_its_name_starts_without_its_runs(client):
    name, headers = _add_assistant(client)
    first = client.get(f"/api/assistants/{name}").json()["id"]
    assert len(first) == 8 and int(first, 16) >= 0
    changed = client.patch(f"/api/assistants/{name}", json={"description": "still me"}, headers=OWNER_HEADERS)
    assert changed.json()["id"] == first
    assert client.post("/api/entries", json=_entry(), headers=headers).status_code == 200

    client.delete(f"/api/assistants/{name}", headers=OWNER_HEADERS)
    again = client.post("/api/assistants", json={"name": name, "boards": [ASSISTANT_BOARD]}, headers=OWNER_HEADERS).json()
    assert again["id"] != first
    assert client.post("/api/entries", json=_entry(), headers=headers).status_code == 401
    assert client.post("/api/entries", json=_entry(), headers=issue_token(name)).status_code == 200


def test_the_owner_exports_every_assistant_as_yaml_without_tokens(client):
    name, _ = _add_assistant(client)
    changes = {"description": 'says "hi"', "skills": ["building"], "addons": ["web"], "addon_instructions": {"web": "Cite pages."}}
    assistant_id = client.patch(f"/api/assistants/{name}", json=changes, headers=OWNER_HEADERS).json()["id"]
    assert client.get("/api/assistants/export").status_code == 401
    response = client.get("/api/assistants/export", headers=OWNER_HEADERS)
    assert response.status_code == 200
    assert "assistants.yaml" in response.headers["content-disposition"]
    text = response.text
    assert "version: 1" in text and "run." not in text
    block = text[text.index(f"  - name: {name}"):]
    assert block.splitlines()[1:9] == [
        f'    id: "{assistant_id}"',
        '    description: "says \\"hi\\""',
        '    manifest: ""',
        "    active: true",
        f'    boards: ["{ASSISTANT_BOARD}"]',
        '    skills: ["building"]',
        '    addons: ["web"]',
        '    addon_instructions: {"web": "Cite pages."}',
    ]


def test_the_list_can_leave_out_manifests(client):
    name = f"m-{uuid.uuid4().hex[:8]}"
    body = {"name": name, "manifest": "Objective: a long standing job.", "boards": []}
    assert client.post("/api/assistants", json=body, headers=OWNER_HEADERS).status_code == 200

    full = {a["name"]: a for a in client.get("/api/assistants", headers=OWNER_HEADERS).json()}
    assert full[name]["manifest"] == "Objective: a long standing job."
    listed = {a["name"]: a for a in client.get("/api/assistants?manifests=false", headers=OWNER_HEADERS).json()}
    assert "manifest" not in listed[name]
    assert {key: value for key, value in full[name].items() if key != "manifest"} == listed[name]
    assert client.get(f"/api/assistants/{name}", headers=OWNER_HEADERS).json()["manifest"] == "Objective: a long standing job."
