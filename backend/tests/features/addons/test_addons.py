"""
Tests for defining add-ons (the owner's side), with a stand-in for
Composio: web, code and github are there from the start and stay; a new
add-on's guide starts from its kind's template; a sandbox add-on's service
must be one of the sandbox's own tools; only the owner sees or changes
add-ons; an assistant is given add-ons by name, with instructions kept only
for the ones it has and shown only to the owner; the AGENTS.md preview
holds each add-on's guide and the owner's instructions; a removed add-on
is taken off its assistants (a new one of that name starts with none), and an
assistant has at most one add-on per Composio service; a Composio add-on shows
its toolkit's tools, and connects through Composio's sign-in page, keeping
the account only once Composio confirms it fits.
"""

import uuid

import pytest

from conftest import ASSISTANT_BOARD, OWNER_HEADERS, SCOUT_HEADERS

from app.integrations import composio_client

STUDIO_PAGE = "http://localhost:5173/studio/addons"


def _addon(client, service="gmail", **fields) -> str:
    name = f"a-{uuid.uuid4().hex[:8]}"
    body = {"name": name, "kind": "composio", "service": service, **fields}
    response = client.post("/api/addons", json=body, headers=OWNER_HEADERS)
    assert response.status_code == 200, response.text
    return name


@pytest.fixture
def composio(monkeypatch):
    """A stand-in Composio for the catalog and connecting."""
    accounts = {
        "ca_mail": {"id": "ca_mail", "status": "ACTIVE", "user_id": "open-studio", "toolkit": {"slug": "gmail"}},
        "ca_other_user": {"id": "ca_other_user", "status": "ACTIVE", "user_id": "someone", "toolkit": {"slug": "gmail"}},
        "ca_pending": {"id": "ca_pending", "status": "INITIATED", "user_id": "open-studio", "toolkit": {"slug": "gmail"}},
    }
    monkeypatch.setattr(composio_client, "list_toolkit_tools", lambda toolkit, query="": [
        {"slug": "GMAIL_FETCH_EMAILS", "name": "Fetch emails", "description": "Read mail", "tags": ["readOnlyHint"]},
    ])
    monkeypatch.setattr(composio_client, "create_connect_link", lambda user, toolkit, back: f"https://connect.test/{toolkit}?back={back}")
    monkeypatch.setattr(composio_client, "get_connected_account", lambda account: accounts[account])


def test_the_built_in_add_ons_are_there_and_stay(client):
    listed = {addon["name"]: addon for addon in client.get("/api/addons", headers=OWNER_HEADERS).json()}
    assert {"web", "code", "github"} <= set(listed)
    assert listed["code"]["kind"] == "sandbox" and listed["code"]["built_in"]
    assert listed["code"]["guide"].startswith("**What it is:** a shell")
    assert client.delete("/api/addons/code", headers=OWNER_HEADERS).status_code == 409
    assert client.get("/api/addons").status_code == 401
    assert client.get("/api/addons", headers=SCOUT_HEADERS).status_code == 401


def test_a_new_add_ons_guide_starts_from_its_template(client):
    name = _addon(client)
    addon = next(one for one in client.get("/api/addons", headers=OWNER_HEADERS).json() if one["name"] == name)
    assert "reading, searching and drafting email" in addon["guide"] and "call_addon_tool" in addon["guide"]
    assert addon["account"] == "" and not addon["built_in"]
    changed = client.patch(f"/api/addons/{name}", json={"guide": "Mail, as the studio's assistant."}, headers=OWNER_HEADERS)
    assert changed.json()["guide"] == "Mail, as the studio's assistant."
    assert _addon(client, guide="My own words.")
    bad = {"name": "x-shell", "kind": "sandbox", "service": "shell"}
    assert client.post("/api/addons", json=bad, headers=OWNER_HEADERS).status_code == 422
    assert client.post("/api/addons", json={"name": name, "kind": "composio", "service": "exa"}, headers=OWNER_HEADERS).status_code == 409


def test_an_assistant_gets_add_ons_by_name_with_its_own_instructions(client):
    mail = _addon(client)
    name = f"g-{uuid.uuid4().hex[:8]}"
    body = {"name": name, "boards": [ASSISTANT_BOARD], "addons": ["web", mail],
            "addon_instructions": {mail: "Draft replies; never send.", "code": "dropped: not one of its add-ons"}}
    assistant = client.post("/api/assistants", json=body, headers=OWNER_HEADERS).json()
    assert assistant["addons"] == ["web", mail]
    assert assistant["addon_instructions"] == {mail: "Draft replies; never send."}
    assert client.get(f"/api/assistants/{name}").json()["addon_instructions"] == {}
    unknown = client.patch(f"/api/assistants/{name}", json={"addons": ["no-such-addon"]}, headers=OWNER_HEADERS)
    assert unknown.status_code == 422 and "no-such-addon" in unknown.json()["detail"]

    preview = client.get(f"/api/assistants/{name}/agents-md", headers=OWNER_HEADERS)
    assert preview.status_code == 200 and client.get(f"/api/assistants/{name}/agents-md").status_code == 401
    text = preview.text
    assert f"### {mail}" in text and "Not connected yet" in text and "Draft replies; never send." in text
    assert "Nothing picked for you yet" in text
    client.patch(f"/api/assistants/{name}", json={"addon_picks": {mail: {"GMAIL_FETCH_EMAILS": "on", "GMAIL_SEND_EMAIL": "ask"}}},
                 headers=OWNER_HEADERS)
    text = client.get(f"/api/assistants/{name}/agents-md", headers=OWNER_HEADERS).text
    assert "You may call: GMAIL_FETCH_EMAILS. Needs the owner's approval first: GMAIL_SEND_EMAIL. Everything else is off." in text
    assert "### web" in text and f"You may add to and comment on: {ASSISTANT_BOARD}." in text


def test_a_removed_add_on_is_taken_off_its_assistants_and_its_name_starts_fresh(client):
    mail = _addon(client)
    name = f"g-{uuid.uuid4().hex[:8]}"
    body = {"name": name, "boards": [ASSISTANT_BOARD], "addons": ["web", mail], "addon_instructions": {mail: "Drafts only."}}
    client.post("/api/assistants", json=body, headers=OWNER_HEADERS)
    assert client.delete(f"/api/addons/{mail}", headers=OWNER_HEADERS).status_code == 204
    assistant = client.get(f"/api/assistants/{name}", headers=OWNER_HEADERS).json()
    assert assistant["addons"] == ["web"] and assistant["addon_instructions"] == {} and assistant["addon_picks"] == {}
    client.post("/api/addons", json={"name": mail, "kind": "composio", "service": "outlook"}, headers=OWNER_HEADERS)
    assert client.get(f"/api/assistants/{name}", headers=OWNER_HEADERS).json()["addons"] == ["web"]
    kit = client.post("/api/runs", json={"assistant": name, "boards": ["*"]}, headers=OWNER_HEADERS).json()
    assert kit["run"]["addons"] == ["web"]


def test_an_assistant_has_at_most_one_add_on_per_service(client):
    work, home = _addon(client), _addon(client)
    body = {"name": f"g-{uuid.uuid4().hex[:8]}", "boards": [ASSISTANT_BOARD], "addons": [work, home]}
    refused = client.post("/api/assistants", json=body, headers=OWNER_HEADERS)
    assert refused.status_code == 422 and "both gmail" in refused.json()["detail"]
    body["addons"] = [work, "code", "github"]
    assistant = client.post("/api/assistants", json=body, headers=OWNER_HEADERS).json()
    assert client.patch(f"/api/assistants/{assistant['name']}", json={"addons": [work, home]}, headers=OWNER_HEADERS).status_code == 422


def test_a_composio_add_on_shows_its_tools_and_connects_through_composio(client, composio):
    mail = _addon(client)
    catalog = client.get(f"/api/addons/{mail}/catalog", headers=OWNER_HEADERS).json()
    assert catalog == [{"tool": "GMAIL_FETCH_EMAILS", "name": "Fetch emails", "description": "Read mail", "tags": ["readOnlyHint"]}]
    assert client.get("/api/addons/web/catalog", headers=OWNER_HEADERS).status_code == 400

    link = client.post(f"/api/addons/{mail}/connect", json={"return_url": STUDIO_PAGE}, headers=OWNER_HEADERS)
    assert link.json()["url"] == f"https://connect.test/gmail?back={STUDIO_PAGE}"
    elsewhere = client.post(f"/api/addons/{mail}/connect", json={"return_url": "https://evil.test/"}, headers=OWNER_HEADERS)
    assert elsewhere.status_code == 400

    for wrong in ("ca_other_user", "ca_pending"):
        refused = client.post(f"/api/addons/{mail}/connection", json={"connected_account_id": wrong}, headers=OWNER_HEADERS)
        assert refused.status_code == 400, wrong
    kept = client.post(f"/api/addons/{mail}/connection", json={"connected_account_id": "ca_mail"}, headers=OWNER_HEADERS)
    assert kept.status_code == 200 and kept.json()["account"] == "ca_mail"
