"""
Tests for the studio choosing an assistant's skills: adding an assistant
chooses them from its setup (what it's for, manifest, boards' briefs, add-ons
and the owner's instructions), never offering the skills every run gets, the
owner's own or ones the owner left out; every run gets the choice, minus what
the owner left out and any skill gone from the catalog since; a change to its
setup chooses again, a change to its own picks or left-out ones doesn't; a
stale choice is made again when its page is opened; a model that fails keeps
the last choice; and without an OpenRouter key nothing is chosen. The model
is a stand-in, never OpenRouter.
"""

import json
import uuid

import pytest
from sqlmodel import Session

from conftest import OWNER_HEADERS

from app.database import engine
from app.features.assistants import skill_choice
from app.features.assistants.models import Assistant
from app.features.skills import skill_chooser


@pytest.fixture
def model(monkeypatch):
    """The studio can ask a model, and this stand-in answers: each call's prompt is kept, and it
    chooses the names in `model.reply` (a list) or fails (an exception)."""

    class StandIn:
        reply: object = ["gathering-sources", "studio-writeup"]
        prompts: list[str] = []

    def fake_ask(system: str, user: str, model_name: str) -> str:
        StandIn.prompts.append(user)
        if isinstance(StandIn.reply, Exception):
            raise StandIn.reply
        return json.dumps([{"name": name, "reason": f"Needs {name}."} for name in StandIn.reply])

    StandIn.prompts = []
    monkeypatch.setattr(skill_choice, "can_choose", lambda: True)
    monkeypatch.setattr(skill_chooser, "ask_llm", fake_ask)
    return StandIn


def _add_assistant(client, **fields) -> str:
    name = f"c-{uuid.uuid4().hex[:8]}"
    board = {"slug": f"b-{uuid.uuid4().hex[:6]}", "name": "Lamps", "description": "Paper lamps from polyhedra.", "assistants": []}
    assert client.post("/api/boards", json=board, headers=OWNER_HEADERS).status_code == 200
    body = {"name": name, "boards": [board["slug"]], "description": "Finds lamp references", **fields}
    assert client.post("/api/assistants", json=body, headers=OWNER_HEADERS).status_code == 200, body
    return name


def _get(client, name: str) -> dict:
    return client.get(f"/api/assistants/{name}", headers=OWNER_HEADERS).json()


def _run_skills(client, name: str) -> list[str]:
    kit = client.post("/api/runs", json={"assistant": name, "boards": ["*"]}, headers=OWNER_HEADERS).json()
    return client.get(f"/api/runs/{kit['run']['id']}/sandbox", headers=OWNER_HEADERS).json()["skills"]


def test_adding_an_assistant_chooses_its_skills_from_its_setup(client, model):
    name = _add_assistant(client, manifest="Study one lamp maker a week.", skills=["building"],
                          addons=["web"], addon_instructions={"web": "Prefer makers' own pages."})
    assistant = _get(client, name)
    assert assistant["chosen_skills"] == [
        {"name": "gathering-sources", "reason": "Needs gathering-sources."},
        {"name": "studio-writeup", "reason": "Needs studio-writeup."},
    ]
    assert assistant["skills"] == ["building"] and assistant["skills_chosen_at"]
    prompt = model.prompts[0]
    for words in ("Finds lamp references", "Study one lamp maker a week.", "Paper lamps from polyhedra.",
                  "- web (sandbox: web)", "Prefer makers' own pages."):
        assert words in prompt
    offered = [line[2:].split(":")[0] for line in prompt.split("The catalog:\n")[1].splitlines()]
    assert "building" not in offered and "open-studio" not in offered and "leading-assistants" not in offered
    assert "gathering-sources" in offered


def test_every_run_gets_the_choice_minus_what_the_owner_left_out(client, model):
    name = _add_assistant(client, skills=["building"])
    assert _run_skills(client, name)[-3:] == ["building", "gathering-sources", "studio-writeup"]

    calls = len(model.prompts)
    client.patch(f"/api/assistants/{name}", json={"skills_left_out": ["studio-writeup"]}, headers=OWNER_HEADERS)
    assert _run_skills(client, name)[-2:] == ["building", "gathering-sources"]
    assert len(model.prompts) == calls

    client.patch(f"/api/assistants/{name}", json={"manifest": "Now also write up each study."}, headers=OWNER_HEADERS)
    assert len(model.prompts) == calls + 1
    assert "studio-writeup" not in model.prompts[-1].split("The catalog:\n")[1]


def test_a_chosen_skill_gone_from_the_catalog_is_dropped_quietly(client, model):
    name = _add_assistant(client)
    with Session(engine) as db:
        assistant = db.get(Assistant, name)
        assistant.chosen_skills = [*assistant.chosen_skills, {"name": "gone-skill", "reason": "x"}]
        db.add(assistant)
        db.commit()
    skills = _run_skills(client, name)
    assert "gone-skill" not in skills and "gathering-sources" in skills


def test_a_stale_choice_is_made_again_when_its_page_is_opened(client, model):
    name = _add_assistant(client)
    calls = len(model.prompts)
    _get(client, name)
    assert len(model.prompts) == calls

    with Session(engine) as db:
        assistant = db.get(Assistant, name)
        assistant.skills_chosen_for = "an older catalog"
        db.add(assistant)
        db.commit()
    model.reply = ["building"]
    assert [skill["name"] for skill in _get(client, name)["chosen_skills"]] == ["building"]


def test_a_failing_model_keeps_the_last_choice(client, model):
    name = _add_assistant(client)
    model.reply = RuntimeError("OpenRouter is down")
    client.patch(f"/api/assistants/{name}", json={"manifest": "Something new."}, headers=OWNER_HEADERS)
    assert [skill["name"] for skill in _get(client, name)["chosen_skills"]] == ["gathering-sources", "studio-writeup"]


def test_without_an_openrouter_key_nothing_is_chosen(client):
    name = _add_assistant(client)
    assert _get(client, name)["chosen_skills"] == []
    again = client.post(f"/api/assistants/{name}/choose-skills", headers=OWNER_HEADERS)
    assert again.status_code == 409 and "OPENROUTER_API_KEY" in again.json()["detail"]


def test_only_the_owner_asks_for_a_new_choice(client, model):
    name = _add_assistant(client)
    assert client.post(f"/api/assistants/{name}/choose-skills").status_code == 401
    model.reply = ["building"]
    chosen = client.post(f"/api/assistants/{name}/choose-skills", headers=OWNER_HEADERS).json()["chosen_skills"]
    assert [skill["name"] for skill in chosen] == ["building"]
