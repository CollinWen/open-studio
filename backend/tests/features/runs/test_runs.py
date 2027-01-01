"""
Tests for runs (every assistant token is one): only the owner issues a token and
gets a kit (token, MCP address, prompt, the line that sets up a sandbox per harness); a token reaches only its
boards, or all its assistant's boards ("*"), and each call is checked against the
assistant's boards too; it records the run on what it adds, can't edit or link
entries on other boards, plans and comments only on its boards (a plan that
names none lands on a one-board run's board), and stops working when the run is
finished, runs out or its assistant is paused; it lasts 4 hours unless asked, at
most 90 days; a run gets all its assistant's add-ons unless it asks for fewer,
and never one its assistant lacks; a run leaves a link to its harness's
session (a web address, while it's live, on an allowed site) that only the
owner and the run's assistant see, and its plans and comments narrow to one run.
"""

import uuid

from datetime import datetime, timezone

from conftest import ASSISTANT_BOARD, OWNER_HEADERS, SCOUT_HEADERS, issue_token
from app.features.runs import service

NINETY_DAYS = 90 * 24 * 60


def _add_assistant(client, addons: list[str] | None = None) -> tuple[str, dict]:
    """A new assistant on ASSISTANT_BOARD and "second", and a token for all its boards."""
    name = f"r-{uuid.uuid4().hex[:8]}"
    body = {"name": name, "boards": [ASSISTANT_BOARD, "second"], "addons": addons or []}
    response = client.post("/api/assistants", json=body, headers=OWNER_HEADERS)
    assert response.status_code == 200, response.text
    return name, issue_token(name)


def _start(client, assistant: str, headers=OWNER_HEADERS, **fields):
    body = {"assistant": assistant, "boards": [ASSISTANT_BOARD], **fields}
    return client.post("/api/runs", json=body, headers=headers)


def _bearer(kit: dict) -> dict:
    return {"Authorization": f"Bearer {kit['token']}"}


def _entry(board: str = ASSISTANT_BOARD) -> dict:
    return {"board": board, "title": f"t {uuid.uuid4().hex}", "description": "why"}


def _second_board(client):
    client.post("/api/boards", json={"slug": "second", "name": "Second"}, headers=OWNER_HEADERS)


def test_the_owner_starts_a_run_and_gets_a_kit(client):
    _second_board(client)
    name, _ = _add_assistant(client, addons=["web"])
    response = _start(client, name)
    assert response.status_code == 200, response.text
    kit = response.json()
    assert kit["token"].startswith("run.")
    assert kit["mcp_url"] == kit["api_url"] + "/mcp"
    assert kit["run"]["scopes"] == ["addon:web", f"board:{ASSISTANT_BOARD}"]
    assert kit["run"]["assistant_id"] == client.get(f"/api/assistants/{name}").json()["id"]
    assert kit["run"]["boards"] == [ASSISTANT_BOARD]
    assert kit["run"]["state"] == "starting"
    assert "Your manifest" in kit["prompt"] and "studio-collaborator" in kit["prompt"]
    assert "WebFetch" in kit["setups"]["claude_code"]["allowed_tools"]
    assert kit["sandbox_url"] == f"{kit['api_url']}/api/runs/current/sandbox.sh"
    for harness in ("pi", "claude_code"):
        command = kit["setups"][harness]["command"]
        assert "\n" not in command and command.startswith(f"export OPEN_STUDIO_TOKEN={kit['token']}; curl ")
        assert f"{kit['sandbox_url']}?harness={harness}" in command and command.endswith("| sh")


def test_a_run_adds_only_to_its_board_and_is_recorded(client):
    _second_board(client)
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    added = client.post("/api/entries", json=_entry(), headers=_bearer(kit))
    assert added.status_code == 200, added.text
    assert added.json()["added_by"] == f"assistant:{name}"
    other_board = client.post("/api/entries", json=_entry("second"), headers=_bearer(kit))
    assert other_board.status_code == 403

    run = client.get(f"/api/runs/{kit['run']['id']}", headers=OWNER_HEADERS).json()
    assert run["added"] == [added.json()["id"]]


def test_finishing_a_run_ends_its_token(client):
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    finished = client.post(f"/api/runs/{kit['run']['id']}/finish", json={"summary": "done"}, headers=_bearer(kit))
    assert finished.json()["state"] == "done"
    assert finished.json()["summary"] == "done"
    assert client.post("/api/entries", json=_entry(), headers=_bearer(kit)).status_code == 401


def test_pausing_the_assistant_stops_its_runs(client):
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    client.patch(f"/api/assistants/{name}", json={"active": False}, headers=OWNER_HEADERS)
    assert client.post("/api/entries", json=_entry(), headers=_bearer(kit)).status_code == 401


def test_a_run_gets_only_add_ons_its_assistant_has(client):
    name, _ = _add_assistant(client, addons=["web", "code"])
    refused = _start(client, name, addons=["web", "github"])
    assert refused.status_code == 403
    assert "github" in refused.json()["detail"]
    narrowed = _start(client, name, addons=["code"])
    assert narrowed.json()["run"]["addons"] == ["code"]
    assert narrowed.json()["run"]["scopes"] == ["addon:code", f"board:{ASSISTANT_BOARD}"]


def test_a_token_lasts_four_hours_unless_asked_and_at_most_ninety_days(client):
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    expires = datetime.fromisoformat(kit["run"]["expires_at"]).replace(tzinfo=timezone.utc)
    hours_left = (expires - datetime.now(timezone.utc)).total_seconds() / 3600
    assert 3.9 < hours_left <= 4
    assert _start(client, name, minutes=20).status_code == 200
    assert _start(client, name, minutes=NINETY_DAYS).status_code == 200
    assert _start(client, name, minutes=NINETY_DAYS + 1).status_code == 403


def test_only_the_owner_issues_tokens(client):
    name, headers = _add_assistant(client, addons=["web"])
    assert _start(client, name, headers=headers).status_code == 401
    assert _start(client, name, headers=SCOUT_HEADERS).status_code == 401
    assert _start(client, name, headers={}).status_code == 401


def test_a_token_reaches_only_its_boards(client):
    _second_board(client)
    client.post("/api/boards", json={"slug": "third", "name": "Third"}, headers=OWNER_HEADERS)
    name, _ = _add_assistant(client, addons=["web"])
    assert _start(client, name, boards=["third"]).status_code == 403
    kit = _start(client, name, boards=[ASSISTANT_BOARD, "second"]).json()
    assert kit["run"]["scopes"] == ["addon:web", f"board:{ASSISTANT_BOARD}", "board:second"]
    assert f"## {ASSISTANT_BOARD} (" in kit["prompt"] and "## second (" in kit["prompt"] and "## third" not in kit["prompt"]
    for board in (ASSISTANT_BOARD, "second"):
        assert client.post("/api/entries", json=_entry(board), headers=_bearer(kit)).status_code == 200

    # Taken off a board, the assistant can't reach it on a token that names it.
    client.patch(f"/api/assistants/{name}", json={"boards": ["second"]}, headers=OWNER_HEADERS)
    assert client.post("/api/entries", json=_entry(), headers=_bearer(kit)).status_code == 403


def test_a_token_for_all_boards_follows_the_assistants_boards(client):
    _second_board(client)
    name, headers = _add_assistant(client)
    assert client.post("/api/entries", json=_entry("second"), headers=headers).status_code == 200
    client.patch(f"/api/assistants/{name}", json={"boards": [ASSISTANT_BOARD]}, headers=OWNER_HEADERS)
    assert client.post("/api/entries", json=_entry("second"), headers=headers).status_code == 403
    assert client.post("/api/entries", json=_entry(), headers=headers).status_code == 200
    assert _start(client, name, boards=["*", ASSISTANT_BOARD]).status_code == 403


def test_a_run_gets_every_add_on_its_assistant_has(client):
    name, _ = _add_assistant(client, addons=["web", "code"])
    kit = client.post("/api/runs", json={"assistant": name, "boards": ["*"]}, headers=OWNER_HEADERS).json()
    assert kit["run"]["addons"] == ["web", "code"]
    assert "Your add-ons: web, code" in kit["prompt"]
    assert "every board you're signed on to" in kit["prompt"]


def test_a_run_token_cannot_start_more_runs(client):
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    assert _start(client, name, headers=_bearer(kit)).status_code == 401


def test_only_the_owner_lists_runs_and_others_cannot_see_one(client):
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    assert client.get("/api/runs").status_code == 401
    assert client.get(f"/api/runs/{kit['run']['id']}", headers=SCOUT_HEADERS).status_code == 404
    listed = client.get("/api/runs", params={"assistant": name}, headers=OWNER_HEADERS).json()
    assert listed[0]["id"] == kit["run"]["id"]  # newest first
    assert {run["assistant"] for run in listed} == {name}



def _entries_on_two_boards(client) -> tuple[dict, dict, dict]:
    """A run on ASSISTANT_BOARD, an assistant entry on that board, and one on "second"."""
    _second_board(client)
    name, assistant_headers = _add_assistant(client, addons=["web"])
    mine = client.post("/api/entries", json=_entry(), headers=assistant_headers).json()
    elsewhere = client.post("/api/entries", json=_entry("second"), headers=assistant_headers).json()
    return _start(client, name).json(), mine, elsewhere


def test_a_run_cannot_edit_or_link_entries_on_other_boards(client):
    kit, mine, elsewhere = _entries_on_two_boards(client)
    edit = client.patch(f"/api/entries/{elsewhere['id']}", json={"title": "x"}, headers=_bearer(kit))
    assert edit.status_code == 403
    link = {"builds_on_id": mine["id"], "note": "n"}
    assert client.post(f"/api/entries/{elsewhere['id']}/builds-on", json=link, headers=_bearer(kit)).status_code == 403


def test_a_run_has_full_use_of_its_own_board(client):
    kit, mine, elsewhere = _entries_on_two_boards(client)
    assert client.patch(f"/api/entries/{mine['id']}", json={"title": "y"}, headers=_bearer(kit)).status_code == 200
    # Its entries may point at entries on other boards; only changing those is out of reach.
    back = {"builds_on_id": elsewhere["id"], "note": "n"}
    assert client.post(f"/api/entries/{mine['id']}/builds-on", json=back, headers=_bearer(kit)).status_code == 200
    assert client.get(f"/api/entries/{elsewhere['id']}", headers=_bearer(kit)).status_code == 200


def test_a_run_works_over_plain_http_without_any_harness(client):
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    run_path = f"/api/runs/{kit['run']['id']}"
    assert client.get(run_path, headers=_bearer(kit)).json()["boards"] == [ASSISTANT_BOARD]
    assert client.get("/api/search", params={"q": "x"}, headers=_bearer(kit)).status_code == 200
    assert client.post("/api/entries", json=_entry(), headers=_bearer(kit)).status_code == 200
    added = client.post("/api/entries", json=_entry(), headers=_bearer(kit)).json()
    comment = {"entry_id": added["id"], "kind": "finding", "text": "found it"}
    assert client.post("/api/comments", json=comment, headers=_bearer(kit)).status_code == 200
    assert client.post("/api/runs/plans", json={"text": "next"}, headers=_bearer(kit)).status_code == 200
    assert client.post(f"{run_path}/finish", json={"summary": "done"}, headers=_bearer(kit)).status_code == 200


def test_the_list_counts_what_each_run_did_on_its_own(client):
    name, _ = _add_assistant(client)
    busy, quiet = _start(client, name).json(), _start(client, name).json()
    added = [client.post("/api/entries", json=_entry(), headers=_bearer(busy)).json()["id"] for _ in range(2)]
    client.post("/api/comments", json={"entry_id": added[0], "kind": "finding", "text": "x"}, headers=_bearer(busy))
    for text in ("one", "two", "three"):
        client.post("/api/runs/plans", json={"text": text}, headers=_bearer(busy))

    listed = {run["id"]: run for run in client.get(f"/api/runs?assistant={name}", headers=OWNER_HEADERS).json()}
    record = listed[busy["run"]["id"]]
    assert (record["added"], record["plans"], record["comments"]) == (added, 3, 1)
    assert record["last_active_at"] > record["created_at"]
    nothing = listed[quiet["run"]["id"]]
    assert (nothing["added"], nothing["plans"], nothing["comments"]) == ([], 0, 0)
    assert client.get(f"/api/runs/{busy['run']['id']}", headers=OWNER_HEADERS).json()["plans"] == 3


def test_older_runs_come_a_page_at_a_time(client, monkeypatch):
    monkeypatch.setattr(service, "LIST_LIMIT", 2)
    name, _ = _add_assistant(client)  # Its first run.
    newest = [_start(client, name).json()["run"]["id"] for _ in range(2)][::-1]

    first = client.get("/api/runs", params={"assistant": name}, headers=OWNER_HEADERS).json()
    assert [run["id"] for run in first] == newest
    older = client.get("/api/runs", params={"assistant": name, "before": first[-1]["created_at"]}, headers=OWNER_HEADERS).json()
    assert len(older) == 1 and older[0]["id"] not in newest


def test_a_runs_plans_and_comments_stay_on_its_board(client):
    _second_board(client)
    name, assistant_headers = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    elsewhere = client.post("/api/entries", json=_entry("second"), headers=assistant_headers).json()

    unnamed = client.post("/api/runs/plans", json={"text": "starting"}, headers=_bearer(kit))
    assert unnamed.status_code == 200, unnamed.text
    assert unnamed.json()["board"] == ASSISTANT_BOARD
    assert client.post("/api/runs/plans", json={"text": "x", "board": "second"}, headers=_bearer(kit)).status_code == 403
    about_elsewhere = {"kind": "finding", "text": "seen", "entry_id": elsewhere["id"]}
    assert client.post("/api/comments", json=about_elsewhere, headers=_bearer(kit)).status_code == 403


def test_plans_and_comments_narrow_to_one_run(client):
    _second_board(client)
    name, assistant_headers = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    run_id = kit["run"]["id"]
    client.post("/api/runs/plans", json={"text": "on the run"}, headers=_bearer(kit))
    client.post("/api/runs/plans", json={"board": ASSISTANT_BOARD, "text": "off it"}, headers=assistant_headers)
    plans = client.get(f"/api/runs/notes?run={run_id}", headers=OWNER_HEADERS).json()
    assert [plan["text"] for plan in plans] == ["on the run"]
    assert client.get(f"/api/runs/notes?run={run_id}").status_code == 401


def test_a_run_leaves_its_session_link_for_the_owner(client):
    _second_board(client)
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    assert kit["run"]["session_url"] == ""
    assert "set_run_session" in kit["prompt"]
    link = "https://claude.ai/code/session_abc"
    response = client.post(f"/api/runs/{kit['run']['id']}/session", json={"url": f" {link} "}, headers=_bearer(kit))
    assert response.status_code == 200, response.text
    assert response.json()["session_url"] == link
    listed = client.get(f"/api/runs?assistant={name}", headers=OWNER_HEADERS).json()
    assert listed[0]["session_url"] == link


def test_a_run_that_ran_out_takes_no_session_link(client):
    from datetime import datetime, timedelta, timezone

    from sqlmodel import Session

    from app.database import engine
    from app.features.runs.models import Run

    _second_board(client)
    name, _ = _add_assistant(client, addons=["web"])
    run_id = _start(client, name).json()["run"]["id"]
    with Session(engine) as db:
        run = db.get(Run, run_id)
        run.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.add(run)
        db.commit()
    late = client.post(f"/api/runs/{run_id}/session", json={"url": "https://claude.ai/code/s"}, headers=OWNER_HEADERS)
    assert late.status_code == 409


def test_a_session_link_must_be_a_web_address_and_the_run_live(client):
    _second_board(client)
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    run_id = kit["run"]["id"]
    bad = client.post(f"/api/runs/{run_id}/session", json={"url": "javascript:alert(1)"}, headers=_bearer(kit))
    assert bad.status_code == 422
    client.post(f"/api/runs/{run_id}/finish", json={"summary": "done"}, headers=OWNER_HEADERS)
    late = client.post(f"/api/runs/{run_id}/session", json={"url": "https://claude.ai/code/s"}, headers=OWNER_HEADERS)
    assert late.status_code == 409


def test_only_the_owner_or_the_runs_assistant_sets_its_session(client):
    _second_board(client)
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    response = client.post(f"/api/runs/{kit['run']['id']}/session", json={"url": "https://claude.ai/code/s"}, headers=SCOUT_HEADERS)
    assert response.status_code == 404


def _allow_session_sites(monkeypatch, *sites: str) -> None:
    from dataclasses import replace

    from app.features.runs import run_kit, service

    for module in (service, run_kit):
        monkeypatch.setattr(module, "settings", replace(module.settings, session_link_sites=sites))


def test_a_session_link_goes_only_to_an_allowed_site(client, monkeypatch):
    _allow_session_sites(monkeypatch, "claude.ai")
    _second_board(client)
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    assert "(on claude.ai)" in kit["prompt"]
    url = f"/api/runs/{kit['run']['id']}/session"
    for elsewhere in ["https://claude.ai.example.com/s", "https://notclaude.ai/s", "https://example.com/claude.ai"]:
        assert client.post(url, json={"url": elsewhere}, headers=_bearer(kit)).status_code == 422, elsewhere
    assert client.post(url, json={"url": "https://code.claude.ai/s"}, headers=_bearer(kit)).status_code == 200

    _allow_session_sites(monkeypatch)
    assert client.post(url, json={"url": "https://example.com/s"}, headers=_bearer(kit)).status_code == 200


def test_a_session_link_a_browser_would_open_elsewhere_is_refused(client, monkeypatch):
    # Python reads each of these as claude.ai (or a subdomain of it); a browser opens evil.example.
    _allow_session_sites(monkeypatch, "claude.ai")
    _second_board(client)
    name, _ = _add_assistant(client, addons=["web"])
    kit = _start(client, name).json()
    url = f"/api/runs/{kit['run']['id']}/session"
    for disguised in [
        "https://evil.example\\@claude.ai/code/s",
        "https://evil.example\\.claude.ai/code/s",
        "https://evil.example:443\\@claude.ai/code/s",
        "https://claude.ai@evil.example/s",
        "https://me@claude.ai/code/s",
        "https://evil.example%5C@claude.ai/s",
    ]:
        response = client.post(url, json={"url": disguised}, headers=_bearer(kit))
        assert response.status_code == 422, disguised
    assert client.post(url, json={"url": "https://claude.ai/code/session_01abc"}, headers=_bearer(kit)).status_code == 200


def test_a_run_starts_works_and_is_done(client):
    kit = client.post("/api/runs", json={"assistant": "scout", "boards": ["*"]}, headers=OWNER_HEADERS).json()
    run_url = f"/api/runs/{kit['run']['id']}"
    headers = {"Authorization": f"Bearer {kit['token']}"}
    assert client.get(run_url, headers=OWNER_HEADERS).json()["state"] == "starting"

    status = client.post(f"{run_url}/status", json={"text": "reading the brief"}, headers=headers).json()
    assert status["state"] == "working" and status["status"] == "reading the brief" and status["started_at"]

    client.post(f"{run_url}/finish", json={"summary": "read it"}, headers=headers)
    assert client.get(run_url, headers=OWNER_HEADERS).json()["state"] == "done"
    assert client.post(f"{run_url}/status", json={"text": "more"}, headers=OWNER_HEADERS).status_code == 409
