"""
Tests for the owner's OK on texted actions, from the webhook to the answer:
publishing and starting a run are held, not done, whatever the model wants;
a 👍 on the studio's question, or a "yes", runs them; a 👍 on another text, a
reaction that isn't a thumbs-up or comes from another number, and an OK given
too late do nothing; anything else the owner texts drops them; and private
additions and plain changes need no OK.
"""

import json
from datetime import datetime, timedelta, timezone

import pytest
from sqlmodel import Session, select

from app.database import engine
from app.features.entries.models import Entry
from app.features.texting import owner_approval
from app.features.texting.models import HeldAction

from .conftest import link_owner_phone, post_webhook, reaction, text_message, tool_call


def _publish_asked(sent_texts, model, title: str) -> str:
    """Link the phone, then have the model add an entry as public; returns the asking text's message id."""
    link_owner_phone(sent_texts)
    model.replies.extend([
        tool_call("add_entry", title=title, description="Cone 6.", visibility="public"),
        {"content": f"I'll add {title} as public. A thumbs-up or yes to go ahead."},
    ])
    post_webhook(text_message("add my kiln notes, public", message_id="ask"))
    return f"sent_{len(sent_texts)}"


@pytest.fixture
def title(request) -> str:
    """An entry title of the test's own, so entries other tests added don't count."""
    return f"Kiln notes ({request.node.name})"


def _entry(title: str) -> Entry | None:
    with Session(engine) as db:
        return db.exec(select(Entry).where(Entry.title == title)).first()


def test_publishing_is_held_whatever_the_model_wants(sent_texts, model, title):
    _publish_asked(sent_texts, model, title)
    assert _entry(title) is None
    assert "Waiting for the owner's OK" in model.shown[-1][-1]["content"]
    assert sent_texts[-1][1].startswith("I'll add " + title + " as public")


def test_a_thumbs_up_on_the_question_runs_it(sent_texts, model, title):
    asked_in = _publish_asked(sent_texts, model, title)
    assert post_webhook(reaction(asked_in)).json()["done"] == "approving"
    entry = _entry(title)
    assert entry is not None and entry.visibility == "public"
    assert sent_texts[-1][1].startswith(f"Added \u201c{title}\u201d, now public:")
    # Once run, a second 👍 finds nothing left to do.
    texts_before = len(sent_texts)
    post_webhook(reaction(asked_in, kind="custom", emoji="👍"))
    assert len(sent_texts) == texts_before


@pytest.mark.parametrize("reply", ["yes", "Yes!", "ok", "👍", "do it"])
def test_a_yes_runs_it_without_asking_the_model_again(sent_texts, model, reply, title):
    _publish_asked(sent_texts, model, title)
    turns_before = len(model.shown)
    post_webhook(text_message(reply, message_id="yes"))
    assert _entry(title) is not None and len(model.shown) == turns_before


def test_other_reactions_do_nothing(sent_texts, model, title):
    asked_in = _publish_asked(sent_texts, model, title)
    assert post_webhook(reaction(asked_in, kind="love")).json()["done"] == "ignored: not a thumbs-up"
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


def test_a_run_is_held_and_private_additions_are_not(sent_texts, model):
    link_owner_phone(sent_texts)
    model.replies.extend([
        tool_call("start_run", assistant="scout", task="look around"),
        tool_call("add_entry", title="Private kiln notes", description="x"),
        {"content": "Added the note; a thumbs-up starts scout."},
    ])
    post_webhook(text_message("note this and start scout"))
    assert _entry("Private kiln notes") is not None
    with Session(engine) as db:
        assert [action.tool for action in db.exec(select(HeldAction))] == ["start_run"]


@pytest.mark.parametrize(
    "tool, arguments, held",
    [
        ("update_entry", {"entry_id": "e", "visibility": "public"}, True),
        ("update_entry", {"entry_id": "e", "visibility": "unlisted"}, True),
        ("update_entry", {"entry_id": "e", "visibility": "private"}, False),
        ("update_entry", {"entry_id": "e", "title": "x"}, False),
        ("add_entry", {"title": "x"}, False),
        ("comment_on_entry", {"entry_id": "e", "text": "x"}, False),
        ("start_run", {"assistant": "scout"}, True),
    ],
)
def test_what_needs_an_ok(tool, arguments, held):
    assert owner_approval.needs_approval(tool, json.dumps(arguments)) is held
