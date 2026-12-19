"""
Tests for the skill chooser: the model is shown the assistant's setup and the
catalog, and only catalog names come back, once each, with a short reason, at
most as many as asked; a reply that isn't a list chooses nothing; an empty
catalog asks no model. The model is a stand-in, never OpenRouter.
"""

import json

from app.features.skills import skill_chooser
from app.features.skills.schemas import SkillOut

CATALOG = [
    SkillOut(name="building", description="Write code for the owner.", source="skills"),
    SkillOut(name="gathering-sources", description="Find and judge sources.", source="skills"),
    SkillOut(name="studio-writeup", description="Write an HTML page for an entry.", source="skills"),
]


def _model_replies(monkeypatch, reply) -> list[tuple[str, str]]:
    asked: list[tuple[str, str]] = []

    def fake_ask(system: str, user: str, model: str) -> str:
        asked.append((system, user))
        return reply if isinstance(reply, str) else json.dumps(reply)

    monkeypatch.setattr(skill_chooser, "ask_llm", fake_ask)
    return asked


def test_the_model_sees_the_setup_and_the_catalog(monkeypatch):
    asked = _model_replies(monkeypatch, [{"name": "gathering-sources", "reason": "It researches."}])
    chosen = skill_chooser.choose_skills("What it's for: finds sources", CATALOG, most=3)
    assert chosen == [skill_chooser.ChosenSkill("gathering-sources", "It researches.")]
    system, user = asked[0]
    assert "never more than 3" in system
    assert "finds sources" in user and "- building: Write code for the owner." in user


def test_only_catalog_names_come_back_once_each_and_at_most_as_many_as_asked(monkeypatch):
    reply = [
        {"name": "made-up", "reason": "x"},
        {"name": "building", "reason": "  It   builds.  "},
        {"name": "building", "reason": "again"},
        "studio-writeup",
        {"name": "gathering-sources", "reason": "y" * 500},
    ]
    _model_replies(monkeypatch, "Here you go:\n```json\n" + json.dumps(reply) + "\n```")
    chosen = skill_chooser.choose_skills("setup", CATALOG, most=2)
    assert [skill.name for skill in chosen] == ["building", "studio-writeup"]
    assert chosen[0].reason == "It builds."
    long_reason = skill_chooser.choose_skills("setup", CATALOG, most=3)[2].reason
    assert len(long_reason) == skill_chooser.REASON_MAX_LENGTH


def test_a_reply_that_isnt_a_list_chooses_nothing_and_an_empty_catalog_asks_no_one(monkeypatch):
    asked = _model_replies(monkeypatch, {"name": "building"})
    assert skill_chooser.choose_skills("setup", CATALOG, most=3) == []
    assert skill_chooser.choose_skills("setup", [], most=3) == []
    assert len(asked) == 1
