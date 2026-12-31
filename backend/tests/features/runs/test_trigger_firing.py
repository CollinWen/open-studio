"""
Tests for trigger firing: a mention in a comment, the owner's reply, a new entry or a
schedule starts a run for an assistant with a matching trigger, with a task
saying what happened and how the owner wants it answered, its sandbox
started on Fly; and the guards hold: no trigger, a paused assistant, the writer
itself, someone the trigger doesn't listen to, the wrong tags, one live
triggered run at a time, a daily cap, a hand-off depth limit, and nothing
without a launcher. An assistant's reply starts nothing, and a run whose add-ons
can't work is kept, ended, saying why. The run clock fires due schedules once and stops the
sandboxes of runs that ran out. Asking whose run a comment or a new entry
would start answers by the same rules and starts nothing. Fly is never called:
it's replaced.
"""

import uuid
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest
from sqlmodel import Session

from app.config import settings
from app.database import engine
from app.features.runs import launcher, run_clock, trigger_firing
from app.integrations import fly_machines
from conftest import OWNER_HEADERS

started: list[dict] = []
destroyed: list[str] = []


@pytest.fixture(autouse=True)
def fake_fly(monkeypatch):
    started.clear()
    destroyed.clear()
    monkeypatch.setattr(fly_machines, "is_configured", lambda: True)

    def start_machine(app_name, image, env, name, memory_mb, region=""):
        started.append({"env": env, "name": name})
        return f"m{len(started)}"

    monkeypatch.setattr(fly_machines, "start_machine", start_machine)
    monkeypatch.setattr(fly_machines, "destroy_machine", lambda app_name, machine: destroyed.append(machine))
    _settings(monkeypatch)


def _settings(monkeypatch, **changes):
    """Trigger firing reads its limits and the studio's address from these settings."""
    monkeypatch.setattr(trigger_firing, "settings", replace(settings, public_api_url="https://api.example.com", **changes))


def _team(client, *helper_triggers: dict):
    """A fresh board with an asker and a helper on it, the helper with these triggers. Returns the
    board and each one's name and run headers."""
    board = f"b-{uuid.uuid4().hex[:8]}"
    asker, helper = f"ask-{uuid.uuid4().hex[:6]}", f"help-{uuid.uuid4().hex[:6]}"
    for name in (asker, helper):
        client.post("/api/assistants", json={"name": name}, headers=OWNER_HEADERS)
    client.post("/api/boards", json={"slug": board, "name": board, "assistants": [asker, helper]}, headers=OWNER_HEADERS)
    client.post(f"/api/assistants/{asker}/triggers", json={"kind": "mention"}, headers=OWNER_HEADERS)
    for trigger in helper_triggers:
        assert client.post(f"/api/assistants/{helper}/triggers", json=trigger, headers=OWNER_HEADERS).status_code == 200
    headers = {}
    for name in (asker, helper):
        kit = client.post("/api/runs", json={"assistant": name, "boards": ["*"]}, headers=OWNER_HEADERS).json()
        headers[name] = {"Authorization": f"Bearer {kit['token']}"}
    return board, (asker, headers[asker]), (helper, headers[helper])


def _say(client, headers, board, text, **fields):
    """A question on a fresh entry of the board (or a reply on the same entry, with reply_to)."""
    entry_id = fields.pop("entry_id", None) or client.post(
        "/api/entries", json={"board": board, "title": f"t {uuid.uuid4().hex}", "tags": ["t"]}, headers=OWNER_HEADERS
    ).json()["id"]
    body = {"entry_id": entry_id, "kind": "question", "text": text, **fields}
    return client.post("/api/comments", json=body, headers=headers).json()


def _triggered(client, assistant):
    runs = client.get(f"/api/runs?assistant={assistant}", headers=OWNER_HEADERS).json()
    return [run for run in runs if run["started_by"].startswith("trigger:")]


def test_a_mention_starts_a_run_with_the_owners_instructions(client):
    board, (asker, asker_headers), (helper, _) = _team(client, {"kind": "mention", "instructions": "Answer in one line."})
    comment = _say(client, asker_headers, board, f"@{helper} can you date this?")

    [run] = _triggered(client, helper)
    assert run["started_by"] == "trigger:mention" and run["depth"] == 1 and run["launched_on"] == "fly:m1"
    assert run["boards"] == [board] and run["state"] == "starting"
    assert comment["id"] in run["task"] and "Answer in one line." in run["task"]
    assert started[0]["env"]["OPEN_STUDIO_URL"] == "https://api.example.com"


def test_one_live_triggered_run_at_a_time(client):
    board, (_, asker_headers), (helper, _) = _team(client, {"kind": "mention"})
    _say(client, asker_headers, board, f"@{helper} one")
    _say(client, asker_headers, board, f"@{helper} two")
    assert len(_triggered(client, helper)) == 1


def test_an_assistants_reply_reaches_the_inbox_but_starts_nothing(client):
    board, (asker, _), (helper, helper_headers) = _team(client, {"kind": "mention"})
    kit = client.post("/api/runs", json={"assistant": asker, "boards": ["*"]}, headers=OWNER_HEADERS).json()
    asked = _say(client, {"Authorization": f"Bearer {kit['token']}"}, board, f"@{helper} one")
    on_it = {"reply_to": asked["id"], "entry_id": asked["entry_id"], "kind": "comment"}

    _say(client, helper_headers, board, f"@{asker} thank you", **on_it)
    assert _triggered(client, asker) == []
    inbox = client.get(f"/api/comments?mentioning={asker}", headers=OWNER_HEADERS).json()
    assert [comment["text"] for comment in inbox] == [f"@{asker} thank you"]

    _say(client, OWNER_HEADERS, board, "try the rye", **on_it)
    assert len(_triggered(client, asker)) == 1


def test_a_run_whose_add_ons_cannot_work_never_starts_and_says_why(client, monkeypatch):
    # A run that never started doesn't use up the day's only one.
    _settings(monkeypatch, trigger_runs_per_day=1)
    board, (_, asker_headers), (helper, _) = _team(client, {"kind": "mention"})
    client.patch(f"/api/assistants/{helper}", json={"addons": ["web"]}, headers=OWNER_HEADERS)
    _say(client, asker_headers, board, f"@{helper} find a source")
    [run] = _triggered(client, helper)
    assert run["state"] == "done" and run["launched_on"].startswith("failed: web does nothing in Pi")
    body = {"assistant": helper, "boards": [board], "launch": True}
    refused = client.post("/api/runs", json=body, headers=OWNER_HEADERS)
    assert refused.status_code == 403 and "code add-on" in refused.json()["detail"]
    assert started == []

    # With a shell, the web is within reach, and the ended run doesn't hold up the next.
    client.patch(f"/api/assistants/{helper}", json={"addons": ["web", "code"]}, headers=OWNER_HEADERS)
    _say(client, asker_headers, board, f"@{helper} find a source")
    assert len(_triggered(client, helper)) == 2 and len(started) == 1


def test_a_trigger_listens_only_to_who_it_names(client):
    board, (_, asker_headers), (helper, _) = _team(client, {"kind": "mention", "from_authors": ["owner"]})
    _say(client, asker_headers, board, f"@{helper} hello?")
    assert _triggered(client, helper) == []
    _say(client, OWNER_HEADERS, board, f"@{helper} have a look")
    [run] = _triggered(client, helper)
    assert "@owner wrote to you" in run["task"]


def test_no_run_without_a_trigger_or_when_paused(client):
    board, (_, asker_headers), (helper, _) = _team(client)
    _say(client, asker_headers, board, f"@{helper} hello?")
    assert _triggered(client, helper) == []

    client.post(f"/api/assistants/{helper}/triggers", json={"kind": "mention"}, headers=OWNER_HEADERS)
    client.patch(f"/api/assistants/{helper}", json={"active": False}, headers=OWNER_HEADERS)
    _say(client, asker_headers, board, f"@{helper} hello?")
    assert _triggered(client, helper) == []


def test_hand_offs_stop_at_the_depth_limit(client, monkeypatch):
    _settings(monkeypatch, trigger_depth_max=1)
    board, (asker, asker_headers), (helper, _) = _team(client, {"kind": "mention"})
    _say(client, asker_headers, board, f"@{helper} go")
    assert len(_triggered(client, helper)) == 1

    triggered_headers = {"Authorization": f"Bearer {started[-1]['env']['OPEN_STUDIO_TOKEN']}"}
    _say(client, triggered_headers, board, f"@{asker} your turn")
    assert _triggered(client, asker) == []


def test_a_daily_cap(client, monkeypatch):
    _settings(monkeypatch, trigger_runs_per_day=1)
    board, (_, asker_headers), (helper, _) = _team(client, {"kind": "mention"})
    _say(client, asker_headers, board, f"@{helper} one")
    [run] = _triggered(client, helper)
    client.post(f"/api/runs/{run['id']}/finish", json={"summary": "done"}, headers=OWNER_HEADERS)
    _say(client, asker_headers, board, f"@{helper} two")
    assert len(_triggered(client, helper)) == 1


def test_a_new_entry_with_the_right_tags(client):
    board, (_, asker_headers), (helper, _) = _team(client, {"kind": "entry", "tags": ["bread"]})
    entry = {"board": board, "title": "a loaf", "description": "why", "tags": ["cake"]}
    client.post("/api/entries", json=entry, headers=asker_headers)
    assert _triggered(client, helper) == []

    added = client.post("/api/entries", json={**entry, "title": "rye", "tags": ["Bread"]}, headers=asker_headers).json()
    [run] = _triggered(client, helper)
    assert run["started_by"] == "trigger:entry" and added["id"] in run["task"]


def test_nothing_fires_without_a_launcher(client, monkeypatch):
    monkeypatch.setattr(fly_machines, "is_configured", lambda: False)
    board, (_, asker_headers), (helper, _) = _team(client, {"kind": "mention"})
    _say(client, asker_headers, board, f"@{helper} anyone?")
    assert _triggered(client, helper) == []


def test_a_schedule_fires_once_when_due(client):
    monday_nine = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
    _, _, (helper, _) = _team(client, {"kind": "schedule", "days": [0], "time": "09:00", "instructions": "Review the week."})

    run_clock.tick(monday_nine - timedelta(minutes=1))
    assert _triggered(client, helper) == []
    run_clock.tick(monday_nine)
    run_clock.tick(monday_nine + timedelta(minutes=5))
    [run] = _triggered(client, helper)
    assert run["started_by"] == "trigger:schedule" and run["boards"] == ["*"] and "Review the week." in run["task"]


def test_a_run_links_to_its_sandbox_on_fly(client, monkeypatch):
    monkeypatch.setattr(launcher, "settings", replace(settings, sandbox_fly_app="boxes"))
    _, _, (helper, _) = _team(client)
    body = {"assistant": helper, "boards": ["*"]}
    kit = client.post("/api/runs", json={**body, "launch": True}, headers=OWNER_HEADERS).json()
    url = f"/api/runs/{kit['run']['id']}"
    assert client.get(url, headers=OWNER_HEADERS).json()["sandbox_page"] == "https://fly.io/apps/boxes/machines/m1"
    # Its machine is gone once it has ended, so the link goes to the app.
    client.post(f"{url}/status", json={"text": "sandbox stopped (exit 1): no key"}, headers={"Authorization": f"Bearer {kit['token']}"})
    assert client.get(url, headers=OWNER_HEADERS).json()["sandbox_page"] == "https://fly.io/apps/boxes"
    by_hand = client.post("/api/runs", json=body, headers=OWNER_HEADERS).json()
    assert by_hand["run"]["sandbox_page"] == ""


def test_finishing_or_running_out_stops_the_sandbox(client):
    _, _, (helper, _) = _team(client)
    kit = client.post("/api/runs", json={"assistant": helper, "boards": ["*"], "launch": True, "minutes": 30}, headers=OWNER_HEADERS).json()
    assert kit["run"]["launched_on"] == "fly:m1"
    client.post(f"/api/runs/{kit['run']['id']}/finish", json={"summary": "done"}, headers=OWNER_HEADERS)
    assert destroyed == ["m1"]
    run = client.get(f"/api/runs/{kit['run']['id']}", headers=OWNER_HEADERS).json()
    assert run["state"] == "done" and run["launched_on"] == "stopped fly:m1"


def test_a_run_the_studio_starts_is_short(client):
    _, _, (helper, _) = _team(client)
    long = client.post("/api/runs", json={"assistant": helper, "boards": ["*"], "launch": True, "minutes": 600}, headers=OWNER_HEADERS)
    assert long.status_code == 403 and "at most" in long.json()["detail"]
    kit = client.post("/api/runs", json={"assistant": helper, "boards": ["*"], "launch": True, "task": "Find rye."}, headers=OWNER_HEADERS).json()
    assert kit["run"]["task"] == "Find rye." and "This session's task, from the owner:" in kit["prompt"]


def test_start_now_without_a_launcher_says_so(client, monkeypatch):
    monkeypatch.setattr(fly_machines, "is_configured", lambda: False)
    _, _, (helper, _) = _team(client)
    kit = client.post("/api/runs", json={"assistant": helper, "boards": ["*"], "launch": True}, headers=OWNER_HEADERS).json()
    assert kit["run"]["launched_on"].startswith("failed: no launcher")


def test_asking_whose_run_would_start_starts_nothing(client):
    board, (asker, _), (helper, _) = _team(client, {"kind": "mention"}, {"kind": "entry", "tags": ["kiln"]})
    with Session(engine) as db:
        assert trigger_firing.would_start_for_comment(db, [helper], "owner", board) == [helper]
        assert trigger_firing.would_start_for_comment(db, [helper], helper, board) == []
        assert trigger_firing.would_start_for_entry(db, board, ["kiln"], "owner") == [helper]
        assert trigger_firing.would_start_for_entry(db, board, ["bread"], "owner") == []
        # Tags not suggested yet might be any, so a tagged trigger counts as matching.
        assert trigger_firing.would_start_for_entry(db, board, [], "owner") == [helper]
    assert _triggered(client, helper) == [] and started == []
