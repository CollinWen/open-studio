"""
Tests for the lead tools (MCP): the owner makes an assistant a lead, and its
run sees its grant; it adds an assistant (paused, led by it) only on the
boards it leads, changes it, starts a run for it, and every change is noted
on its run. It can't touch assistants it doesn't lead, remove one the owner
handed it, or do what the owner unticked; a lead can't be led; a run it
starts gets only the add-ons both it and the assistant have; and turning
the grant off stops its tools at once and gives its assistants back.
"""

import uuid
from dataclasses import replace

import pytest

from app.config import settings
from app.features.assistants import lead_service
from app.integrations import fly_machines
from conftest import ASSISTANT_BOARD, OWNER_HEADERS, issue_token
from test_assistant_tools import _tool


def _name(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:6]}"


@pytest.fixture
def lead(running_client):
    """A lead of its own board (on the research board too, which it doesn't lead), with its run's headers."""
    board, name = _name("lab"), _name("chief")
    running_client.post("/api/boards", json={"slug": board, "name": board}, headers=OWNER_HEADERS)
    running_client.post("/api/assistants", json={"name": name, "boards": [board, ASSISTANT_BOARD]}, headers=OWNER_HEADERS)
    made = running_client.patch(f"/api/assistants/{name}", json={"lead": True, "lead_boards": [board]}, headers=OWNER_HEADERS)
    assert made.status_code == 200, made.text
    return {"name": name, "board": board, "headers": issue_token(name)}


def _ok(result: dict) -> dict:
    assert not result["isError"], result
    return result["structuredContent"]


def _refused(result: dict, words: str) -> None:
    assert result["isError"], result
    assert words in result["content"][0]["text"]


def test_a_lead_sees_its_grant_and_adds_an_assistant(running_client, lead):
    grant = _ok(_tool(running_client, "get_my_lead", {}, lead["headers"]))
    assert grant["boards"] == [lead["board"]]
    assert set(grant["can"]) == {"create", "change", "give", "triggers", "runs", "pause", "remove"}

    helper = _name("helper")
    added = _ok(_tool(running_client, "create_assistant", {
        "name": helper, "description": "d", "manifest": "m", "boards": [lead["board"]],
    }, lead["headers"]))
    assert added["led_by"] == lead["name"] and added["created_by"] == lead["name"] and not added["active"]

    _refused(_tool(running_client, "create_assistant", {
        "name": _name("stray"), "description": "", "manifest": "", "boards": [ASSISTANT_BOARD],
    }, lead["headers"]), "only change boards you lead")
    _refused(_tool(running_client, "change_assistant", {"name": helper, "boards": [lead["board"], ASSISTANT_BOARD]},
                   lead["headers"]), "only change boards you lead")
    changed = _ok(_tool(running_client, "change_assistant", {"name": helper, "manifest": "new job"}, lead["headers"]))
    assert changed["manifest"] == "new job"

    notes = running_client.get("/api/runs/notes", headers=OWNER_HEADERS).json()
    assert any(note["type"] == "change" and helper in note["text"] for note in notes)


def test_a_lead_acts_only_on_its_own_and_as_allowed(running_client, lead):
    _refused(_tool(running_client, "change_assistant", {"name": "scout", "manifest": "x"}, lead["headers"]), "You don't lead scout")

    handed = _name("handed")
    running_client.post("/api/assistants", json={"name": handed, "boards": [lead["board"]]}, headers=OWNER_HEADERS)
    assert running_client.patch(f"/api/assistants/{handed}", json={"led_by": lead["name"]}, headers=OWNER_HEADERS).status_code == 200
    _ok(_tool(running_client, "change_assistant", {"name": handed, "description": "mine now"}, lead["headers"]))
    _refused(_tool(running_client, "remove_assistant", {"name": handed}, lead["headers"]), "only remove assistants you created")

    running_client.patch(f"/api/assistants/{lead['name']}", json={"lead_can": ["pause"]}, headers=OWNER_HEADERS)
    _refused(_tool(running_client, "change_assistant", {"name": handed, "description": "again"}, lead["headers"]), "doesn't let you")
    _ok(_tool(running_client, "set_assistant_paused", {"name": handed, "paused": True}, lead["headers"]))


def test_a_lead_cant_be_led_and_turning_it_off_gives_its_assistants_back(running_client, lead):
    other = _name("other")
    running_client.post("/api/assistants", json={"name": other, "boards": [lead["board"]]}, headers=OWNER_HEADERS)
    running_client.patch(f"/api/assistants/{other}", json={"lead": True}, headers=OWNER_HEADERS)
    refused = running_client.patch(f"/api/assistants/{lead['name']}", json={"led_by": other}, headers=OWNER_HEADERS)
    assert refused.status_code == 422 and "can't be led" in refused.text

    helper = _name("helper")
    _ok(_tool(running_client, "create_assistant", {
        "name": helper, "description": "", "manifest": "", "boards": [lead["board"]],
    }, lead["headers"]))
    running_client.patch(f"/api/assistants/{lead['name']}", json={"lead": False}, headers=OWNER_HEADERS)
    _refused(_tool(running_client, "get_my_lead", {}, lead["headers"]), "turned your lead grant off")
    assert running_client.get(f"/api/assistants/{helper}").json()["led_by"] == ""


def test_a_run_without_the_lead_scope_cant_lead(running_client):
    _refused(_tool(running_client, "get_my_lead", {}, issue_token("scout")), "no lead scope")


def test_a_lead_starts_a_run_for_an_assistant_it_leads(running_client, lead, monkeypatch):
    monkeypatch.setattr(fly_machines, "is_configured", lambda: True)
    monkeypatch.setattr(fly_machines, "start_machine", lambda *args, **kwargs: "m1")
    monkeypatch.setattr(lead_service, "settings", replace(settings, public_api_url="https://api.example.com", trigger_runs_per_day=1))
    helper = _name("helper")
    _ok(_tool(running_client, "create_assistant", {
        "name": helper, "description": "", "manifest": "", "boards": [lead["board"]],
    }, lead["headers"]))
    _refused(_tool(running_client, "start_assistant_run", {"name": helper, "task": "look"}, lead["headers"]), "paused")
    _ok(_tool(running_client, "set_assistant_paused", {"name": helper, "paused": False}, lead["headers"]))

    run = _ok(_tool(running_client, "start_assistant_run", {"name": helper, "task": "look into x"}, lead["headers"]))
    assert run["started_by"] == f"lead:{lead['name']}" and run["boards"] == [lead["board"]] and run["depth"] == 1
    _refused(_tool(running_client, "start_assistant_run", {"name": helper, "task": "again"}, lead["headers"]), "already has a live run")


def test_a_lead_starts_a_run_with_only_the_add_ons_it_has_too(running_client, lead, monkeypatch):
    """The owner hands a lead an assistant with web and code; the lead has none, so its run for it gets
    none. With web alone the lead is refused, since web does nothing in Pi without a shell; once the
    owner gives the lead both, the next run it starts gets both."""
    monkeypatch.setattr(fly_machines, "is_configured", lambda: True)
    monkeypatch.setattr(fly_machines, "start_machine", lambda *args, **kwargs: "m1")
    monkeypatch.setattr(lead_service, "settings", replace(settings, public_api_url="https://api.example.com"))
    helper = _name("searcher")
    running_client.post("/api/assistants", json={"name": helper, "boards": [lead["board"]], "addons": ["web", "code"]}, headers=OWNER_HEADERS)
    running_client.patch(f"/api/assistants/{helper}", json={"led_by": lead["name"]}, headers=OWNER_HEADERS)

    run = _ok(_tool(running_client, "start_assistant_run", {"name": helper, "task": "search for me"}, lead["headers"]))
    assert run["addons"] == [] and not [scope for scope in run["scopes"] if scope.startswith("addon:")]

    running_client.post(f"/api/runs/{run['id']}/finish", json={"summary": "done"}, headers=OWNER_HEADERS)
    running_client.patch(f"/api/assistants/{lead['name']}", json={"addons": ["web"]}, headers=OWNER_HEADERS)
    refused = _tool(running_client, "start_assistant_run", {"name": helper, "task": "web alone"}, lead["headers"])
    assert "web does nothing in Pi without a shell" in str(refused)

    running_client.patch(f"/api/assistants/{lead['name']}", json={"addons": ["web", "code"]}, headers=OWNER_HEADERS)
    run = _ok(_tool(running_client, "start_assistant_run", {"name": helper, "task": "now with the web"}, lead["headers"]))
    assert run["addons"] == ["web", "code"] and "addon:web" in run["scopes"]
