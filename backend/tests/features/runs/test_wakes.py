"""
Tests for wakes: a mention in a comment, a reply or a new entry starts a run for an agent
set to wake on it, with a task saying what woke it and its sandbox started
on Fly; and the guards hold: not for agents that don't wake on it, nor
paused ones, nor the writer itself, one live woken run at a time, a daily
cap, a hand-off depth limit, tags for entry wakes, and nothing at all
without a launcher. Also the owner's "start now" with a task.
Fly is never called: start_machine is replaced.
"""

import uuid
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.features.runs import wakes
from app.integrations import fly_machines
from conftest import OWNER_HEADERS

started: list[dict] = []


@pytest.fixture(autouse=True)
def fake_fly(monkeypatch):
    started.clear()
    monkeypatch.setattr(fly_machines, "is_configured", lambda: True)

    def start_machine(app_name, image, env, name, memory_mb, region=""):
        started.append({"env": env, "name": name})
        return f"m{len(started)}"

    monkeypatch.setattr(fly_machines, "start_machine", start_machine)
    _settings(monkeypatch)


def _settings(monkeypatch, **changes):
    """Wakes read their limits and the studio's address from these settings."""
    monkeypatch.setattr(wakes, "settings", replace(settings, public_api_url="https://api.example.com", **changes))


def _team(client: TestClient, **wakes) -> tuple[str, dict, dict]:
    """A fresh board with an asker and a helper on it; the helper wakes as given. Returns the
    board and each one's run headers."""
    board = f"b-{uuid.uuid4().hex[:8]}"
    asker, helper = f"ask-{uuid.uuid4().hex[:6]}", f"help-{uuid.uuid4().hex[:6]}"
    client.post("/api/agents", json={"name": asker, "wake_on": ["mention"]}, headers=OWNER_HEADERS)
    client.post("/api/agents", json={"name": helper, **wakes}, headers=OWNER_HEADERS)
    client.post("/api/boards", json={"slug": board, "name": board, "agents": [asker, helper]}, headers=OWNER_HEADERS)
    headers = {}
    for name in (asker, helper):
        kit = client.post("/api/runs", json={"agent": name, "boards": ["*"]}, headers=OWNER_HEADERS).json()
        headers[name] = {"Authorization": f"Bearer {kit['token']}"}
    return board, (asker, headers[asker]), (helper, headers[helper])


def _say(client, headers, board, text, **fields):
    """A question on a fresh entry of the board (or a reply on the same entry, with reply_to)."""
    entry_id = fields.pop("entry_id", None) or client.post(
        "/api/entries", json={"board": board, "title": f"t {uuid.uuid4().hex}", "tags": ["t"]}, headers=OWNER_HEADERS
    ).json()["id"]
    body = {"entry_id": entry_id, "kind": "question", "text": text, **fields}
    return client.post("/api/comments", json=body, headers=headers).json()


def _woken_runs(client, agent):
    return [run for run in client.get(f"/api/runs?agent={agent}", headers=OWNER_HEADERS).json() if run["started_by"].startswith("wake:")]


def test_a_mention_wakes_an_agent_set_to_wake_on_it(client):
    board, (asker, asker_headers), (helper, _) = _team(client, wake_on=["mention"])
    comment = _say(client, asker_headers, board, f"@{helper} can you date this?")
    assert comment["mentions"] == [helper]

    [run] = _woken_runs(client, helper)
    assert run["started_by"] == "wake:mention" and run["depth"] == 1 and run["launched_on"] == "fly:m1"
    assert run["boards"] == [board]
    assert comment["id"] in run["task"] and f"@{asker} wrote to you" in run["task"]
    assert started[0]["env"]["OPEN_STUDIO_URL"] == "https://api.example.com"

    # Its token is the woken run's own.
    token = started[0]["env"]["OPEN_STUDIO_TOKEN"]
    setup = client.get("/api/runs/current/sandbox", headers={"Authorization": f"Bearer {token}"}).json()
    assert setup["run_id"] == run["id"]


def test_one_live_woken_run_at_a_time_and_a_reply_wakes_who_asked(client):
    board, (asker, asker_headers), (helper, helper_headers) = _team(client, wake_on=["mention"])
    first = _say(client, asker_headers, board, f"@{helper} one")
    _say(client, asker_headers, board, f"@{helper} two")
    assert len(_woken_runs(client, helper)) == 1

    _say(client, helper_headers, board, "done", reply_to=first["id"], entry_id=first["entry_id"], kind="comment")
    assert len(_woken_runs(client, asker)) == 1


def test_the_owner_can_wake_an_agent_by_mentioning_it(client):
    board, _, (helper, _) = _team(client, wake_on=["mention"])
    _say(client, OWNER_HEADERS, board, f"@{helper} have a look at this one")
    [run] = _woken_runs(client, helper)
    assert run["depth"] == 1 and "@owner wrote to you" in run["task"]


def test_no_wake_unless_set_or_when_paused(client):
    board, (_, asker_headers), (helper, _) = _team(client)
    _say(client, asker_headers, board, f"@{helper} hello?")
    assert _woken_runs(client, helper) == []

    client.patch(f"/api/agents/{helper}", json={"wake_on": ["mention"], "active": False}, headers=OWNER_HEADERS)
    _say(client, asker_headers, board, f"@{helper} hello?")
    assert _woken_runs(client, helper) == []


def test_hand_offs_stop_at_the_depth_limit(client, monkeypatch):
    _settings(monkeypatch, wake_depth_max=1)
    board, (asker, asker_headers), (helper, _) = _team(client, wake_on=["mention"])
    _say(client, asker_headers, board, f"@{helper} go")
    [run] = _woken_runs(client, helper)

    woken_headers = {"Authorization": f"Bearer {started[-1]['env']['OPEN_STUDIO_TOKEN']}"}
    _say(client, woken_headers, board, f"@{asker} your turn")
    assert _woken_runs(client, asker) == []
    assert run["depth"] == 1


def test_a_daily_cap(client, monkeypatch):
    _settings(monkeypatch, wake_runs_per_day=1)
    board, (_, asker_headers), (helper, _) = _team(client, wake_on=["mention"])
    _say(client, asker_headers, board, f"@{helper} one")
    [run] = _woken_runs(client, helper)
    client.post(f"/api/runs/{run['id']}/finish", json={"summary": "done"}, headers=OWNER_HEADERS)
    _say(client, asker_headers, board, f"@{helper} two")
    assert len(_woken_runs(client, helper)) == 1


def test_a_new_entry_wakes_agents_on_its_board_with_its_tags(client):
    board, (asker, asker_headers), (helper, _) = _team(client, wake_on=["entry"], wake_tags=["bread"])
    entry = {"board": board, "title": "a loaf", "description": "why", "tags": ["cake"]}
    client.post("/api/entries", json=entry, headers=asker_headers)
    assert _woken_runs(client, helper) == []

    added = client.post("/api/entries", json={**entry, "title": "rye", "tags": ["Bread"]}, headers=asker_headers).json()
    [run] = _woken_runs(client, helper)
    assert run["started_by"] == "wake:entry" and run["boards"] == [board] and added["id"] in run["task"]


def test_nothing_wakes_without_a_launcher(client, monkeypatch):
    monkeypatch.setattr(fly_machines, "is_configured", lambda: False)
    board, (_, asker_headers), (helper, _) = _team(client, wake_on=["mention"])
    _say(client, asker_headers, board, f"@{helper} anyone?")
    assert _woken_runs(client, helper) == []


def test_the_owner_starts_a_run_now_with_a_task(client):
    _, _, (helper, _) = _team(client)
    body = {"agent": helper, "boards": ["*"], "task": "Find three papers on rye.", "launch": True}
    kit = client.post("/api/runs", json=body, headers=OWNER_HEADERS).json()
    assert kit["run"]["task"] == "Find three papers on rye."
    assert kit["run"]["launched_on"] == "fly:m1" and "This session's task, from the owner:" in kit["prompt"]


def test_start_now_without_a_launcher_says_so(client, monkeypatch):
    monkeypatch.setattr(fly_machines, "is_configured", lambda: False)
    _, _, (helper, _) = _team(client)
    kit = client.post("/api/runs", json={"agent": helper, "boards": ["*"], "launch": True}, headers=OWNER_HEADERS).json()
    assert kit["run"]["launched_on"].startswith("failed: no launcher")
