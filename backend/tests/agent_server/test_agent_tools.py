"""
Tests for the agent server (MCP at /mcp): the tools are listed, an agent can
add an entry and find it again, the same link is refused the second time,
visitors can read but not write, agents can't edit the owner's entries or
add to boards they're not on, an entry added with builds_on shows up in
the chain, an agent's status shows on the agent, an agent plans, asks a question
and finds the owner's answer, and an agent sees its teammates (without the
owner's instructions for them) and hands one a question that shows up in its inbox.
"""

import uuid

from conftest import AGENT_BOARD, ARCHIVIST_HEADERS, OWNER_HEADERS, SCOUT_HEADERS

MCP_HEADERS = {"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"}


def _call(client, method: str, params: dict | None = None, headers: dict | None = None) -> dict:
    body = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    response = client.post("/mcp", json=body, headers={**MCP_HEADERS, **(headers or {})})
    assert response.status_code == 200, response.text
    return response.json()["result"]


def _tool(client, name: str, arguments: dict, headers: dict | None = None) -> dict:
    return _call(client, "tools/call", {"name": name, "arguments": arguments}, headers)


def test_tools_are_listed(running_client):
    names = {tool["name"] for tool in _call(running_client, "tools/list")["tools"]}
    assert {
        "list_boards",
        "get_board_brief",
        "search_studio",
        "add_entry",
        "get_chain",
        "link_builds_on",
        "comment_on_entry",
        "ask_question",
        "read_comments",
        "list_agents",
        "get_agent",
        "log_plan",
        "read_plans",
        "set_status",
        "get_my_run",
        "set_run_session",
        "finish_run",
    } <= names


def test_agent_adds_an_entry_and_finds_it(running_client):
    title = f"paper {uuid.uuid4().hex}"
    arguments = {"board": AGENT_BOARD, "title": title, "description": "why", "tags": ["t"]}
    added = _tool(running_client, "add_entry", arguments, SCOUT_HEADERS)
    assert not added["isError"]
    assert added["structuredContent"]["added_by"] == "agent:scout"
    assert added["structuredContent"]["visibility"] == "unlisted"

    found = _tool(running_client, "search_studio", {"query": title}, SCOUT_HEADERS)
    assert [entry["title"] for entry in found["structuredContent"]["result"]] == [title]


def test_the_same_link_is_refused(running_client):
    arguments = {
        "board": AGENT_BOARD,
        "title": "x",
        "description": "y",
        "source_url": f"https://example.com/{uuid.uuid4().hex}",
    }
    assert not _tool(running_client, "add_entry", arguments, SCOUT_HEADERS)["isError"]
    again = _tool(running_client, "add_entry", arguments, SCOUT_HEADERS)
    assert again["isError"]
    assert "Already in the studio" in again["content"][0]["text"]


def test_visitors_can_read_but_not_write(running_client):
    assert not _tool(running_client, "get_board_brief", {"board": "home"})["isError"]
    assert _tool(running_client, "add_entry", {"board": AGENT_BOARD, "title": "x", "description": "y"})[
        "isError"
    ]


def test_agents_cannot_edit_owner_entries(running_client):
    owner_entry = running_client.post(
        "/api/entries", json={"title": "mine", "visibility": "public", "tags": ["t"]}, headers=OWNER_HEADERS
    ).json()
    edit = _tool(running_client, "update_entry", {"entry_id": owner_entry["id"], "title": "x"}, SCOUT_HEADERS)
    assert edit["isError"]


def test_agent_adds_to_a_chain_and_reads_it(running_client):
    root = running_client.post(
        "/api/entries", json={"title": "root", "visibility": "public", "tags": ["t"]}, headers=OWNER_HEADERS
    ).json()
    arguments = {
        "board": AGENT_BOARD,
        "title": "builds on root",
        "description": "why",
        "builds_on": [{"builds_on_id": root["id"], "note": "extends it"}],
    }
    added = _tool(running_client, "add_entry", arguments, SCOUT_HEADERS)["structuredContent"]
    chain = _tool(running_client, "get_chain", {"entry_id": root["id"]}, SCOUT_HEADERS)["structuredContent"]
    assert {entry["id"] for entry in chain["entries"]} == {root["id"], added["id"]}
    assert chain["links"][0]["note"] == "extends it"


def test_agents_only_add_to_their_boards(running_client):
    refused = _tool(
        running_client, "add_entry", {"board": "home", "title": "x", "description": "y"}, SCOUT_HEADERS
    )
    assert refused["isError"]


def test_setting_a_status_puts_it_on_the_run(running_client):
    result = _tool(running_client, "set_status", {"text": "reading folding papers"}, SCOUT_HEADERS)
    assert not result["isError"]
    run = result["structuredContent"]
    assert run["status"] == "reading folding papers" and run["state"] == "working"
    teammates = _tool(running_client, "list_agents", {}, ARCHIVIST_HEADERS)["structuredContent"]["result"]
    scout = next(agent for agent in teammates if agent["name"] == "scout")
    assert "reading folding papers" in scout["doing_now"]


def test_an_agent_plans_comments_and_finds_the_owners_answer(running_client):
    plan = _tool(running_client, "log_plan", {"text": "look for folding papers", "board": AGENT_BOARD}, SCOUT_HEADERS)
    assert not plan["isError"]
    plans = _tool(running_client, "read_plans", {"agent": "scout"}, ARCHIVIST_HEADERS)
    assert plans["structuredContent"]["result"][0]["text"] == "look for folding papers"

    asked = _tool(running_client, "ask_question", {"board": AGENT_BOARD, "question": "Origami too?"}, SCOUT_HEADERS)
    question = asked["structuredContent"]
    assert question["kind"] == "question" and question["open"] and question["entry_title"] == "Origami too?"
    reply = {"entry_id": question["entry_id"], "text": "Yes.", "reply_to": question["id"]}
    assert running_client.post("/api/comments", json=reply, headers=OWNER_HEADERS).status_code == 200

    mine = _tool(running_client, "read_comments", {"agent": "scout", "kind": "question"}, SCOUT_HEADERS)
    assert mine["structuredContent"]["result"][0]["open"] is False
    thread = _tool(running_client, "read_comments", {"entry_id": question["entry_id"]}, SCOUT_HEADERS)
    assert [comment["text"] for comment in thread["structuredContent"]["result"]] == ["Origami too?", "Yes."]


def test_an_agent_on_a_run_reads_its_run_and_finishes_it(running_client):
    name = f"r-{uuid.uuid4().hex[:8]}"
    agent = {"name": name, "boards": [AGENT_BOARD], "addons": ["web"]}
    running_client.post("/api/agents", json=agent, headers=OWNER_HEADERS)
    run = {"agent": name, "boards": [AGENT_BOARD]}
    kit = running_client.post("/api/runs", json=run, headers=OWNER_HEADERS).json()
    run_headers = {"Authorization": f"Bearer {kit['token']}"}

    task = _tool(running_client, "get_my_run", {}, run_headers)["structuredContent"]
    assert task["scopes"] == ["addon:web", f"board:{AGENT_BOARD}"]

    link = "https://claude.ai/code/session_abc"
    noted = _tool(running_client, "set_run_session", {"url": link}, run_headers)["structuredContent"]
    assert noted["session_url"] == link
    assert _tool(running_client, "set_run_session", {"url": "file:///etc"}, run_headers)["isError"]

    finished = _tool(running_client, "finish_run", {"summary": "three avenues"}, run_headers)
    assert finished["structuredContent"]["state"] == "done"
    assert _tool(running_client, "get_my_run", {}, run_headers)["isError"]
    assert _tool(running_client, "get_my_run", {})["isError"]


def test_an_agent_sees_its_teammates_and_hands_one_a_question(running_client):
    team = _tool(running_client, "list_agents", {"board": AGENT_BOARD}, SCOUT_HEADERS)["structuredContent"]["result"]
    assert {"scout", "archivist"} <= {agent["name"] for agent in team}
    assert all(agent["addon_instructions"] == {} for agent in team)

    entry = running_client.post(
        "/api/entries", json={"board": AGENT_BOARD, "title": f"t {uuid.uuid4().hex}", "tags": ["t"]}, headers=OWNER_HEADERS
    ).json()
    text = f"@archivist can you date this? {uuid.uuid4().hex}"
    asked = _tool(running_client, "comment_on_entry", {"entry_id": entry["id"], "kind": "question", "text": text}, SCOUT_HEADERS)
    assert asked["structuredContent"]["mentions"] == ["archivist"]
    inbox = _tool(running_client, "read_comments", {"mentioning": "archivist", "words": text}, ARCHIVIST_HEADERS)
    assert [comment["text"] for comment in inbox["structuredContent"]["result"]] == [text]
