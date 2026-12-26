"""
Tests for the one list of the sandbox's own add-ons: each says what it
turns on in every harness and has a guide; every studio has each of them
from the start (browser among them); a run with browser may run
studio-shot in Claude Code, and in Pi without code it gets no sandbox, told that
the browser needs a shell (its AGENTS.md says so too); every run may run studio-upload in Claude Code.
"""

import uuid

from conftest import ASSISTANT_BOARD, OWNER_HEADERS

from app.features.addons.sandbox_addons import HARNESSES, SANDBOX_ADDONS, harness_tools


def test_each_sandbox_add_on_says_what_it_turns_on_in_every_harness():
    for addon in SANDBOX_ADDONS.values():
        assert set(addon.tools) == set(HARNESSES), addon.service
        assert addon.guide.startswith("**What it is:**")
        # In Pi a tool without a shell of its own must say what's missing.
        assert addon.tools["pi"] or addon.without_a_shell_in_pi, addon.service
    assert harness_tools("claude_code", ["browser", "browser"]).count("Bash(studio-shot:*)") == 1


def test_browser_is_built_in_and_reaches_both_harnesses(client):
    listed = {addon["name"]: addon for addon in client.get("/api/addons", headers=OWNER_HEADERS).json()}
    assert set(SANDBOX_ADDONS) <= set(listed) and listed["browser"]["built_in"]

    name = f"b-{uuid.uuid4().hex[:8]}"
    assistant = {"name": name, "boards": [ASSISTANT_BOARD], "addons": ["browser"]}
    assert client.post("/api/assistants", json=assistant, headers=OWNER_HEADERS).status_code == 200
    run = client.post("/api/runs", json={"assistant": name, "boards": [ASSISTANT_BOARD]}, headers=OWNER_HEADERS).json()["run"]

    claude = client.get(f"/api/runs/{run['id']}/sandbox?harness=claude_code", headers=OWNER_HEADERS).json()
    assert {"Bash(studio-shot:*)", "Bash(studio-upload:*)"} <= set(claude["allowed_tools"])
    assert "Bash " not in claude["command"].split("--allowedTools")[1] + " "
    pi = client.get(f"/api/runs/{run['id']}/sandbox?harness=pi", headers=OWNER_HEADERS)
    assert pi.status_code == 409 and "browser does nothing in Pi without a shell" in pi.json()["detail"]
    agents_md = client.get(f"/api/assistants/{name}/agents-md", headers=OWNER_HEADERS).text
    assert "so in Pi there is no browser" in agents_md
