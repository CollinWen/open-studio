"""
Tests for the owner's OK on texted actions, from the webhook to the answer:
publishing is held whatever the model wants, and the studio's own line, not
the model's words, says what waits; a 👍 on that text, or a "yes", runs it; a
👍 on another text, a reaction that isn't a lone thumbs-up or comes from
another number, an OK given too late, and anything else the owner texts do
nothing; an answer that fails drops what it held; a run, a change to an entry
visitors see, and a comment that would start a run through a trigger are held
too, while private additions and plain changes are not.
"""

import json
from datetime import datetime, timedelta, timezone

import pytest
from sqlmodel import Session, select

from app.database import engine
from app.features.assistants import triggers as triggers_service
from app.features.assistants.schemas import TriggerCreate
from app.features.entries.models import Entry
from app.features.runs import trigger_firing
from app.features.texting import conversation, owner_approval
from app.features.texting.models import HeldAction
from app.features.texting.studio_tools import run_tool

from .conftest import link_owner_phone, post_webhook, reaction, text_message, tool_call


@pytest.fixture
def title(request) -> str:
    """An entry title of the test's own, so entries other tests added don't count."""
    return f"Kiln notes ({request.node.name})"


def _publish_asked(sent_texts, model, title: str, model_says: str = "I've prepared it.") -> str:
    """Link the phone, then have the model add an entry as public; returns the asking text's message id."""
    link_owner_phone(sent_texts)
    model.replies.extend([
        tool_call("add_entry", title=title, description="Cone 6.", visibility="public"),
        {"content": model_says},
    ])
    post_webhook(text_message("add my kiln notes, public", message_id="ask"))
    return f"sent_{len(sent_texts)}"


def _entry(title: str) -> Entry | None:
    with Session(engine) as db:
        return db.exec(select(Entry).where(Entry.title == title)).first()


def _add(title: str, visibility: str = "private") -> str:
    return json.loads(run_tool("add_entry", json.dumps({"title": title, "description": "x", "visibility": visibility})))["id"]


def test_publishing_is_held_and_the_studio_says_what_waits(sent_texts, model, title):
    # Whatever the model asks about, the studio's own line names what an OK would do.
    _publish_asked(sent_texts, model, title, model_says="Want me to pin your bread note?")
    assert _entry(title) is None
    assert "Held for the owner's OK" in model.shown[-1][-1]["content"]
    text = sent_texts[-1][1]
    assert text.startswith("Want me to pin your bread note?")
    assert text.endswith(f"Waiting for your OK: add \u201c{title}\u201d to home as public. A 👍 on this text or a yes goes ahead.")


def test_a_thumbs_up_on_the_question_runs_it(sent_texts, model, title):
    asked_in = _publish_asked(sent_texts, model, title)
    assert post_webhook(reaction(asked_in)).json()["done"] == "approving"
    entry = _entry(title)
    assert entry is not None and entry.visibility == "public"
    assert sent_texts[-1][1].startswith(f"Done: add \u201c{title}\u201d to home as public. http")
    # Once run, a second 👍 finds nothing left to do.
    texts_before = len(sent_texts)
    post_webhook(reaction(asked_in, kind="custom", emoji="👍"))
    assert len(sent_texts) == texts_before


@pytest.mark.parametrize("reply", ["yes", "Yes!", "ok", "👍", "👍🏽", "do it"])
def test_a_yes_runs_it_without_asking_the_model_again(sent_texts, model, title, reply):
    _publish_asked(sent_texts, model, title)
    turns_before = len(model.shown)
    post_webhook(text_message(reply, message_id="yes"))
    assert _entry(title) is not None and len(model.shown) == turns_before


@pytest.mark.parametrize("reply", ["👍 but not yet", "ok wait", "no"])
def test_a_yes_with_more_to_it_is_not_a_yes(sent_texts, model, title, reply):
    _publish_asked(sent_texts, model, title)
    post_webhook(text_message(reply, message_id="not-yes"))
    assert _entry(title) is None


def test_other_reactions_do_nothing(sent_texts, model, title):
    asked_in = _publish_asked(sent_texts, model, title)
    assert post_webhook(reaction(asked_in, kind="love")).json()["done"] == "ignored: not a thumbs-up"
    assert post_webhook(reaction(asked_in, kind="custom", emoji="👍👎")).json()["done"] == "ignored: not a thumbs-up"
    assert post_webhook(reaction(asked_in, handle="+15559999999")).json()["done"].startswith("ignored")
    post_webhook(reaction("sent_1"))  # a 👍 on an older text, not the question
    assert _entry(title) is None


def test_an_ok_given_too_late_does_nothing(sent_texts, model, title):
    asked_in = _publish_asked(sent_texts, model, title)
    with Session(engine) as db:
        for action in db.exec(select(HeldAction)):
            action.created_at = datetime.now(timezone.utc) - timedelta(minutes=owner_approval.APPROVAL_MINUTES + 1)
            db.add(action)
        db.commit()
    post_webhook(reaction(asked_in))
    assert _entry(title) is None


def test_anything_else_drops_it(sent_texts, model, title):
    asked_in = _publish_asked(sent_texts, model, title)
    model.replies.append({"content": "Sure, left it."})
    post_webhook(text_message("actually, wait", message_id="wait"))
    post_webhook(reaction(asked_in))
    assert _entry(title) is None


def test_an_answer_that_fails_drops_what_it_held(sent_texts, model, title, monkeypatch):
    link_owner_phone(sent_texts)
    replies = [tool_call("add_entry", title=title, description="x", visibility="public")]

    def hold_then_time_out(messages, tools, model_id):
        if replies:
            return replies.pop(0)
        raise TimeoutError()

    monkeypatch.setattr(conversation, "ask_llm_with_tools", hold_then_time_out)
    post_webhook(text_message("publish my kiln notes", message_id="ask"))
    assert "Waiting for your OK" not in sent_texts[-1][1]
    post_webhook(text_message("ok", message_id="ok"))
    assert _entry(title) is None


def test_a_run_is_held_and_private_additions_are_not(sent_texts, model, title):
    link_owner_phone(sent_texts)
    model.replies.extend([
        tool_call("start_run", assistant="scout", task="look around"),
        tool_call("add_entry", title=title, description="x"),
        {"content": "Added the note."},
    ])
    post_webhook(text_message("note this and start scout"))
    assert _entry(title) is not None
    assert sent_texts[-1][1].endswith("Waiting for your OK: start a run for scout: \u201clook around\u201d. A 👍 on this text or a yes goes ahead.")


def test_what_visitors_already_see_is_held_and_private_changes_are_not(sent_texts, title):
    public, private = _add(title + " public", "public"), _add(title + " private")
    retitled = json.dumps({"entry_id": public, "description": "New words"})
    assert owner_approval.approval_needed("update_entry", retitled) == (
        f"change the description of \u201c{title} public\u201d, which visitors can see"
    )
    assert owner_approval.approval_needed("update_entry", json.dumps({"entry_id": public, "visibility": "private"})) is None
    assert owner_approval.approval_needed("update_entry", json.dumps({"entry_id": private, "title": "x"})) is None
    assert owner_approval.approval_needed("update_entry", json.dumps({"entry_id": private, "visibility": "unlisted"})) == (
        f"make \u201c{title} private\u201d unlisted"
    )
    assert owner_approval.approval_needed("comment_on_entry", json.dumps({"entry_id": private, "text": "nice"})) is None


def test_a_comment_or_entry_that_would_start_a_run_is_held(sent_texts, title, monkeypatch):
    monkeypatch.setattr(trigger_firing, "_launcher_ready", lambda: True)
    entry_id = _add(title)  # on home, which scout isn't on
    with Session(engine) as db:
        trigger = triggers_service.add_trigger(db, "scout", TriggerCreate(kind="mention"))
        entry_trigger = triggers_service.add_trigger(db, "scout", TriggerCreate(kind="entry"))
    try:
        comment = json.dumps({"entry_id": entry_id, "text": "@scout go and do it"})
        # scout's mention trigger covers its own boards only; home isn't one, so nothing would start.
        assert owner_approval.approval_needed("comment_on_entry", comment) is None
        research_entry = json.loads(run_tool("add_entry", json.dumps({"title": title + " r", "board": "research"})))["id"]
        on_research = json.dumps({"entry_id": research_entry, "text": "@scout go and do it"})
        assert owner_approval.approval_needed("comment_on_entry", on_research) == (
            f"comment on \u201c{title} r\u201d, which starts a run for scout"
        )
        adding = json.dumps({"title": "Glaze", "board": "research"})
        assert owner_approval.approval_needed("add_entry", adding) == (
            "add \u201cGlaze\u201d to research, which starts a run for scout"
        )
    finally:
        with Session(engine) as db:
            triggers_service.remove_trigger(db, trigger)
            triggers_service.remove_trigger(db, entry_trigger)
