"""
Tests for the add-on relay, the studio's door (an assistant's side), with a
stand-in for Composio: a run lists only the actions the owner picked on or ask
for its assistant, never Composio's own tools, and Composio isn't asked about
an add-on with nothing picked; an "on" action runs at once in the run's one
Composio session (each add-on's account pinned, from the saved policy when
there is one); an "ask" action waits for the owner, who approves it (it runs
then, and the run fetches its result) or declines it; an off action, one
outside the run's add-ons, a token that isn't a run's or the hourly limit are
refused before anything is sent; an add-on not yet connected is never run;
the session is made again when an account or the policy changes; every call,
whatever came of it, is a line on the run's record; and the same works over MCP.
The studio's own search and read are in test_studio_tools.py.
"""

import uuid
from dataclasses import replace

import pytest

from conftest import ASSISTANT_BOARD, OWNER_HEADERS

from app.auth import assistant_write_limit
from app.features.addons import composio_session
from app.integrations import composio_client

MCP_HEADERS = {"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"}
TOOLS = [
    {"slug": "GMAIL_FETCH_EMAILS", "toolkit": {"slug": "gmail"}, "description": "Fetch recent emails", "input_parameters": {"properties": {"max": {}}}},
    {"slug": "GMAIL_CREATE_EMAIL_DRAFT", "toolkit": {"slug": "gmail"}, "description": "Draft an email", "input_parameters": {}},
    {"slug": "GMAIL_SEND_EMAIL", "toolkit": {"slug": "gmail"}, "description": "Send an email", "input_parameters": {}},
    {"slug": "GMAIL_DELETE_EMAIL", "toolkit": {"slug": "gmail"}, "description": "Delete an email", "input_parameters": {}},
    {"slug": "EXA_SEARCH", "toolkit": {"slug": "exa"}, "description": "Search the web", "input_parameters": {}},
    {"slug": "COMPOSIO_SEARCH_TOOLS", "toolkit": {"slug": "composio"}, "description": "Composio's own helper", "input_parameters": {}},
]


@pytest.fixture
def composio(monkeypatch):
    """A stand-in Composio: records sessions and calls, answers like the real one. A session
    has the tools of the toolkits it was made with (all of them when made from a policy)."""
    record = {"sessions": [], "calls": []}

    def create_session(user_id, toolkits, accounts, policy=""):
        record["sessions"].append({"user_id": user_id, "toolkits": toolkits, "accounts": accounts, "policy": policy})
        return f"sess_{len(record['sessions'])}"

    def list_session_tools(session_id):
        made = record["sessions"][int(session_id.removeprefix("sess_")) - 1]
        return [tool for tool in TOOLS if made["policy"] or tool["toolkit"]["slug"] in [*made["toolkits"], "composio"]]

    def run_in_session(session_id, tool, arguments):
        if tool == "GMAIL_DELETE_EMAIL":
            raise composio_client.ComposioRefusedError("Composio refused it: [Session Restriction] not enabled")
        record["calls"].append({"session": session_id, "tool": tool, "arguments": arguments})
        return {"data": {"echo": arguments}, "error": None, "result_type": "completed"}

    def get_connected_account(account):
        toolkit = account.split("_")[1]  # ca_gmail_1 → gmail
        return {"id": account, "status": "ACTIVE", "user_id": "open-studio", "toolkit": {"slug": toolkit}}

    monkeypatch.setattr(composio_client, "create_session", create_session)
    monkeypatch.setattr(composio_client, "list_session_tools", list_session_tools)
    monkeypatch.setattr(composio_client, "run_in_session", run_in_session)
    monkeypatch.setattr(composio_client, "get_connected_account", get_connected_account)
    composio_session.forget_session_tools()
    yield record
    composio_session.forget_session_tools()


def _addon(client, service: str, connect_as: str | None) -> str:
    name = f"{service}-{uuid.uuid4().hex[:6]}"
    client.post("/api/addons", json={"name": name, "kind": "composio", "service": service}, headers=OWNER_HEADERS)
    if connect_as:
        client.post(f"/api/addons/{name}/connection", json={"connected_account_id": connect_as}, headers=OWNER_HEADERS)
    return name


def _setup(client, run_addons=None, search_account="ca_exa_1", picks=None) -> tuple[dict, str, str, str]:
    """A mail add-on and a search add-on (both connected unless told), an assistant with both and
    web, picks (by default: read and draft mail on, send it on ask, search on; delete off), and a run."""
    mail, search = _addon(client, "gmail", "ca_gmail_1"), _addon(client, "exa", search_account)
    assistant = f"r-{uuid.uuid4().hex[:8]}"
    chosen = picks(mail, search) if picks else {
        mail: {"GMAIL_FETCH_EMAILS": "on", "GMAIL_CREATE_EMAIL_DRAFT": "on", "GMAIL_SEND_EMAIL": "ask"},
        search: {"EXA_SEARCH": "on"},
    }
    client.post("/api/assistants", json={
        "name": assistant, "boards": [ASSISTANT_BOARD], "addons": ["web", mail, search], "addon_picks": chosen,
    }, headers=OWNER_HEADERS)
    run = {"assistant": assistant, "boards": ["*"], **({"addons": run_addons(mail, search)} if run_addons else {})}
    kit = client.post("/api/runs", json=run, headers=OWNER_HEADERS).json()
    return {"Authorization": f"Bearer {kit['token']}", "run": kit["run"]["id"]}, assistant, mail, search


def _call(client, headers, tool, arguments):
    return client.post(f"/api/addon-tools/{tool}", json={"arguments": arguments}, headers=_auth(headers))


def _auth(headers):
    return {"Authorization": headers["Authorization"]}


def _record(client, headers, **narrow):
    query = "&".join(f"{key}={value}" for key, value in {"run": headers["run"], **narrow}.items())
    return [(call["tool"], call["state"]) for call in client.get(f"/api/addon-calls?{query}", headers=OWNER_HEADERS).json()]


def test_a_run_lists_only_picked_actions_and_runs_an_on_one_at_once(client, composio):
    headers, _, mail, search = _setup(client)
    listed = client.get("/api/addon-tools", headers=_auth(headers)).json()
    assert [(tool["tool"], tool["addon"], tool["needs_approval"]) for tool in listed] == [
        ("GMAIL_FETCH_EMAILS", mail, False), ("GMAIL_CREATE_EMAIL_DRAFT", mail, False),
        ("GMAIL_SEND_EMAIL", mail, True), ("EXA_SEARCH", search, False)]
    assert [tool["tool"] for tool in client.get("/api/addon-tools?q=draft", headers=_auth(headers)).json()] == ["GMAIL_CREATE_EMAIL_DRAFT"]

    called = _call(client, headers, "EXA_SEARCH", {"query": "folding"}).json()
    assert (called["state"], called["successful"], called["data"]) == ("done", True, {"echo": {"query": "folding"}})
    assert composio["sessions"] == [{"user_id": "open-studio", "toolkits": ["exa", "gmail"],
                                     "accounts": {"exa": "ca_exa_1", "gmail": "ca_gmail_1"}, "policy": ""}]
    assert composio["calls"] == [{"session": "sess_1", "tool": "EXA_SEARCH", "arguments": {"query": "folding"}}]
    line = client.get(f"/api/addon-calls?run={headers['run']}", headers=OWNER_HEADERS).json()[0]
    assert (line["id"], line["addon"], line["arguments"], line["state"]) == (called["call_id"], search, {"query": "folding"}, "done")


def test_an_off_action_is_refused_and_recorded_and_unpicked_services_are_never_asked(client, composio):
    headers, *_ = _setup(client, picks=lambda mail, search: {search: {"EXA_SEARCH": "on"}})
    assert [tool["tool"] for tool in client.get("/api/addon-tools", headers=_auth(headers)).json()] == ["EXA_SEARCH"]
    assert composio["sessions"][0]["toolkits"] == ["exa"]
    refused = _call(client, headers, "GMAIL_DELETE_EMAIL", {"id": "1"})
    assert refused.status_code == 403 and "the owner has it off" in refused.json()["detail"]
    assert composio["calls"] == []
    assert _record(client, headers) == [("GMAIL_DELETE_EMAIL", "refused")]


def test_an_ask_action_waits_for_the_owner_who_approves_it(client, composio):
    headers, *_ = _setup(client)
    waiting = _call(client, headers, "GMAIL_SEND_EMAIL", {"to": "a@example.com"}).json()
    assert (waiting["state"], waiting["successful"]) == ("waiting", False) and composio["calls"] == []
    assert _record(client, headers, state="waiting") == [("GMAIL_SEND_EMAIL", "waiting")]
    assert client.get(f"/api/addon-tools/calls/{waiting['call_id']}", headers=_auth(headers)).json()["state"] == "waiting"

    answered = client.post(f"/api/addon-calls/{waiting['call_id']}/answer", json={"approve": True}, headers=OWNER_HEADERS).json()
    assert (answered["state"], answered["result"]) == ("done", {"echo": {"to": "a@example.com"}})
    assert answered["answered_at"] and composio["calls"][0]["tool"] == "GMAIL_SEND_EMAIL"
    seen = client.get(f"/api/addon-tools/calls/{waiting['call_id']}", headers=_auth(headers)).json()
    assert (seen["state"], seen["result"]) == ("done", {"echo": {"to": "a@example.com"}})
    again = client.post(f"/api/addon-calls/{waiting['call_id']}/answer", json={"approve": True}, headers=OWNER_HEADERS)
    assert again.status_code == 409 and len(composio["calls"]) == 1


def test_the_owner_declines_a_waiting_call_or_its_run_ended(client, composio):
    headers, *_ = _setup(client)
    first = _call(client, headers, "GMAIL_SEND_EMAIL", {}).json()["call_id"]
    second = _call(client, headers, "GMAIL_SEND_EMAIL", {}).json()["call_id"]
    declined = client.post(f"/api/addon-calls/{first}/answer", json={"approve": False, "reason": "not yet"}, headers=OWNER_HEADERS).json()
    assert (declined["state"], declined["reason"]) == ("declined", "not yet")
    client.post(f"/api/runs/{headers['run']}/finish", json={"summary": "done"}, headers=_auth(headers))
    late = client.post(f"/api/addon-calls/{second}/answer", json={"approve": True}, headers=OWNER_HEADERS).json()
    assert late["state"] == "refused" and "run has ended" in late["reason"] and composio["calls"] == []


def test_another_runs_call_and_the_record_are_not_for_a_run(client, composio):
    headers, *_ = _setup(client)
    other, *_ = _setup(client)
    call = _call(client, headers, "GMAIL_SEND_EMAIL", {}).json()["call_id"]
    assert client.get(f"/api/addon-tools/calls/{call}", headers=_auth(other)).status_code == 404
    assert client.get("/api/addon-calls", headers=_auth(headers)).status_code in (401, 403)
    assert client.post(f"/api/addon-calls/{call}/answer", json={"approve": True}, headers=_auth(headers)).status_code in (401, 403)


def test_an_add_on_not_yet_connected_is_never_run(client, composio):
    headers, _, mail, search = _setup(client, search_account=None)
    assert [tool["addon"] for tool in client.get("/api/addon-tools", headers=_auth(headers)).json()] == [mail, mail, mail]
    refused = _call(client, headers, "EXA_SEARCH", {})
    assert refused.status_code == 403 and "is it connected" in refused.json()["detail"]
    assert composio["sessions"][0]["toolkits"] == ["gmail"] and composio["calls"] == []
    assert _record(client, headers) == [("EXA_SEARCH", "refused")]


def test_the_session_is_made_again_when_an_account_or_the_policy_changes(client, composio, monkeypatch):
    headers, _, mail, _ = _setup(client)
    _call(client, headers, "GMAIL_FETCH_EMAILS", {})
    _call(client, headers, "GMAIL_FETCH_EMAILS", {})
    assert len(composio["sessions"]) == 1
    client.post(f"/api/addons/{mail}/connection", json={"connected_account_id": "ca_gmail_2"}, headers=OWNER_HEADERS)
    _call(client, headers, "GMAIL_FETCH_EMAILS", {})
    assert composio["sessions"][-1]["accounts"]["gmail"] == "ca_gmail_2"
    monkeypatch.setattr(composio_session, "settings", replace(composio_session.settings, composio_policy="sc_safe"))
    _call(client, headers, "GMAIL_FETCH_EMAILS", {})
    assert composio["sessions"][-1]["policy"] == "sc_safe"
    assert [call["session"] for call in composio["calls"]] == ["sess_1", "sess_1", "sess_2", "sess_3"]


def test_calls_outside_the_runs_add_ons_are_refused_before_anything_is_sent(client, composio):
    headers, assistant, mail, search = _setup(client, run_addons=lambda mail, search: [mail])
    assert _call(client, headers, "EXA_SEARCH", {}).status_code == 403
    assert _call(client, headers, "SLACK_SEND_MESSAGE", {}).status_code == 403
    assert _call(client, headers, "COMPOSIO_SEARCH_TOOLS", {}).status_code == 403
    assert _call(client, {"Authorization": OWNER_HEADERS["Authorization"]}, "GMAIL_FETCH_EMAILS", {}).status_code == 403
    assert [tool["addon"] for tool in client.get("/api/addon-tools", headers=_auth(headers)).json()] == [mail, mail, mail]
    client.patch(f"/api/assistants/{assistant}", json={"addons": ["web"]}, headers=OWNER_HEADERS)
    assert _call(client, headers, "GMAIL_FETCH_EMAILS", {}).status_code == 403
    assert composio["calls"] == []


def test_a_policy_session_still_runs_only_the_runs_add_ons(client, composio, monkeypatch):
    monkeypatch.setattr(composio_session, "settings", replace(composio_session.settings, composio_policy="sc_safe"))
    headers, *_ = _setup(client, run_addons=lambda mail, search: [mail])
    assert composio["sessions"] == []
    assert [tool["tool"] for tool in client.get("/api/addon-tools", headers=_auth(headers)).json()] == [
        "GMAIL_FETCH_EMAILS", "GMAIL_CREATE_EMAIL_DRAFT", "GMAIL_SEND_EMAIL"]
    assert composio["sessions"][0]["policy"] == "sc_safe"
    assert _call(client, headers, "EXA_SEARCH", {}).status_code == 403 and composio["calls"] == []


def test_composios_refusal_and_the_hourly_limit(client, composio, monkeypatch):
    headers, *_ = _setup(client, picks=lambda mail, search: {mail: {"GMAIL_DELETE_EMAIL": "on"}, search: {"EXA_SEARCH": "on"}})
    assert _call(client, headers, "GMAIL_DELETE_EMAIL", {}).status_code == 403
    assert _record(client, headers) == [("GMAIL_DELETE_EMAIL", "refused")]
    assistant_write_limit.forget_assistant_writes()
    monkeypatch.setattr(assistant_write_limit, "settings", replace(assistant_write_limit.settings, assistant_addon_calls_per_hour=2))
    assert [_call(client, headers, "EXA_SEARCH", {}).status_code for _ in range(3)] == [200, 200, 403]


def test_picks_change_at_once_and_only_for_add_ons_it_has(client, composio):
    headers, assistant, mail, search = _setup(client)
    changed = client.patch(f"/api/assistants/{assistant}", json={"addon_picks": {
        mail: {"GMAIL_FETCH_EMAILS": "ask"}, "not-its-add-on": {"X": "on"}}}, headers=OWNER_HEADERS).json()
    assert changed["addon_picks"] == {mail: {"GMAIL_FETCH_EMAILS": "ask"}}
    assert _call(client, headers, "GMAIL_FETCH_EMAILS", {}).json()["state"] == "waiting"
    assert _call(client, headers, "EXA_SEARCH", {}).status_code == 403
    bad = client.patch(f"/api/assistants/{assistant}", json={"addon_picks": {mail: {"GMAIL_FETCH_EMAILS": "always"}}}, headers=OWNER_HEADERS)
    assert bad.status_code == 422
    dropped = client.patch(f"/api/assistants/{assistant}", json={"addons": ["web", search]}, headers=OWNER_HEADERS).json()
    assert dropped["addon_picks"] == {}


def test_the_same_over_mcp(running_client, composio):
    headers, *_ = _setup(running_client)

    def tool(name, arguments):
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}
        return running_client.post("/mcp", json=body, headers={**MCP_HEADERS, **_auth(headers)}).json()["result"]

    listed = tool("list_addon_tools", {"query": "search"})
    assert [item["tool"] for item in listed["structuredContent"]["result"]] == ["EXA_SEARCH"]
    called = tool("call_addon_tool", {"tool": "EXA_SEARCH", "arguments": {"query": "q"}})
    assert not called["isError"] and called["structuredContent"]["successful"]
    waiting = tool("call_addon_tool", {"tool": "GMAIL_SEND_EMAIL", "arguments": {}})["structuredContent"]
    assert waiting["state"] == "waiting"
    assert tool("get_addon_call", {"call_id": waiting["call_id"]})["structuredContent"]["state"] == "waiting"
    assert tool("call_addon_tool", {"tool": "SLACK_SEND_MESSAGE"})["isError"]
