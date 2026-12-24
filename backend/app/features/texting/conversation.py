"""
Conversation: how the studio answers one text from the owner. It reads the
message (message_parts.py), remembers the last texts between them, lets the
"texting" model (model_settings) look things up and act with the owner's tools
(studio_tools.py) for a few steps, then texts back its answer and keeps both.

One text is answered at a time, in order, so two quick texts don't cross.
Unlinking stops it at once: before it starts, before each tool, and before it
texts back, it checks the phone is still the linked one, and if not it drops
the text without a word. What needs the owner's OK (owner_approval.py:
publishing, starting runs) is held, and the studio's answer ends with a line
the code writes naming it; a "yes" to that, or a 👍 on it (answer_reaction),
runs it without asking the model again. An answer that fails drops what it held. Used by
texting/service.py, which decides whether a text or reaction is the owner's.
"""

import logging
import threading
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlmodel import Session, col, select

from app.database import engine
from app.features.model_settings.current_models import model_for
from app.features.texting.message_parts import ReadMessage, read_parts
from app.features.texting import owner_approval
from app.features.texting.models import TextMessage
from app.features.texting.phone_linking import linked_phone
from app.features.texting.studio_tools import run_tool, tool_specs
from app.integrations import linq_client
from app.integrations.llm_client import ask_llm_with_tools
from app.integrations.openrouter_http import is_configured as openrouter_is_configured

log = logging.getLogger(__name__)

# How much of the conversation the model sees: the last texts, from the last few hours.
HISTORY_TEXTS = 20
HISTORY_HOURS = 12
# The most rounds of tool calls before it must answer.
TOOL_STEPS_MAX = 8
ANSWER_MAX_CHARACTERS = 1500

SYSTEM_PROMPT = """\
You are Open Studio, answering the owner by text. Open Studio is the owner's
collection of their work and interests (projects, sketches, books, links,
notes), split into boards; assistants (other AI programs) work on boards in
runs and leave entries, comments and questions. The owner has full access, and
so do you on their behalf: use the tools to look things up and to do what they
ask. Today is {today}.

How to work:
- Do what they ask, then say in a line or two what you did, with the entry's link.
- When a request is unclear (which board? which entry?), ask one short question
  instead of guessing.
- Publishing, changing what visitors see, and starting a run wait for the
  owner's OK: the tool holds it and tells you, and the studio asks them itself
  under your answer. Don't ask for the OK yourself.
- New entries go on the home board and stay private unless they say otherwise.
  Write a description as "why it's here" in plain sentences, in their words.
- Pictures or videos they sent are listed with the message; add them to an
  entry with media_urls. A voice memo arrives already written down.
- Search before adding a link, so the studio doesn't get it twice.
- This is a text conversation: answer briefly, in plain text, no markdown, no
  headings, no bullet symbols beyond a simple dash.
"""

_one_at_a_time = threading.Lock()


class _Unlinked(Exception):
    """The phone was unlinked while its text was being answered."""


def answer_text(phone: str, chat_id: str, parts: list[dict[str, Any]], text_id: str) -> None:
    """Read one text from the owner's phone (already claimed as row `text_id`) and text back the answer."""
    with _one_at_a_time:
        try:
            _answer(phone, chat_id, parts, text_id)
        except _Unlinked:
            log.info("Dropped a text: its phone was unlinked while it was being answered")


def _answer(phone: str, chat_id: str, parts: list[dict[str, Any]], text_id: str) -> None:
    _check_still_linked(phone)
    linq_client.show_typing(chat_id)
    said = _as_said(read_parts(parts))
    with Session(engine) as db:
        _check_still_linked(phone, db)
        incoming = db.get(TextMessage, text_id)
        if incoming is None:
            raise _Unlinked()
        history = _recent_texts(db, phone, before=incoming)
        incoming.text = said
        db.add(incoming)
        db.commit()
    waiting = owner_approval.held_actions(phone)
    if waiting and owner_approval.is_yes(said):
        _reply(phone, chat_id, owner_approval.run_approved(waiting))
        return
    owner_approval.drop_held(phone)
    try:
        answer = _converse(history, said, phone)
    except _Unlinked:
        raise
    except Exception as error:
        log.exception("Couldn't answer a text")
        owner_approval.drop_held(phone, only_unasked=True)
        answer = f"Sorry, something went wrong on my side ({error.__class__.__name__}). Try again in a moment."
    _reply(phone, chat_id, answer)


def answer_reaction(phone: str, chat_id: str, message_id: str) -> None:
    """A 👍 from the owner's phone on one of the studio's texts: run what that text asked about, if anything."""
    with _one_at_a_time:
        try:
            _check_still_linked(phone)
            waiting = owner_approval.held_actions(phone, asked_in=message_id)
            if not waiting:
                return
            with Session(engine) as db:
                db.add(TextMessage(phone=phone, direction="in", text="👍"))
                db.commit()
            _reply(phone, chat_id, owner_approval.run_approved(waiting))
        except _Unlinked:
            log.info("Dropped a reaction: its phone was unlinked")


def _reply(phone: str, chat_id: str, answer: str) -> None:
    """Text the answer back and keep it. What was held while it was written is named in a line the
    studio adds under it (never cut short), and that text is remembered by its id for a 👍."""
    answer = answer.strip()[:ANSWER_MAX_CHARACTERS] or "Done."
    asking = owner_approval.asking_line(phone)
    answer = f"{answer}\n\n{asking}" if asking else answer
    _check_still_linked(phone)
    sent = linq_client.send_text(phone, answer, chat_id)
    owner_approval.mark_asked(phone, sent.message_id)
    with Session(engine) as db:
        _check_still_linked(phone, db)
        db.add(TextMessage(phone=phone, direction="out", text=answer))
        db.commit()


def _check_still_linked(phone: str, db: Session | None = None) -> None:
    if db is None:
        with Session(engine) as own:
            return _check_still_linked(phone, own)
    link = linked_phone(db)
    if link is None or link.phone != phone:
        raise _Unlinked()


def _converse(history: list[tuple[str, str]], said: str, phone: str) -> str:
    if not openrouter_is_configured():
        return "I can't think right now: the studio has no OpenRouter key."
    today = datetime.now(timezone.utc).date().isoformat()
    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT.format(today=today)}]
    messages += [{"role": "user" if direction == "in" else "assistant", "content": words} for direction, words in history]
    messages.append({"role": "user", "content": said})
    model, tools = model_for("texting"), tool_specs()
    for _ in range(TOOL_STEPS_MAX):
        reply = ask_llm_with_tools(messages, tools, model)
        calls = reply.get("tool_calls") or []
        if not calls:
            return reply.get("content") or ""
        messages.append({"role": "assistant", "content": reply.get("content") or "", "tool_calls": calls})
        for call in calls:
            _check_still_linked(phone)
            function = call.get("function") or {}
            name, arguments = function.get("name", ""), function.get("arguments", "{}")
            waits_for = owner_approval.approval_needed(name, arguments)
            if waits_for:
                result = owner_approval.hold(phone, name, arguments, waits_for)
            else:
                result = run_tool(name, arguments)
            messages.append({"role": "tool", "tool_call_id": call.get("id", ""), "content": result})
    return "That took more steps than I'm allowed in one go. Tell me what's left and I'll carry on."


def _as_said(read: ReadMessage) -> str:
    """The message as the model reads it: the words, then what came with it."""
    lines = [read.text] if read.text else []
    if read.media:
        lines.append("Sent with it (use as media_urls): " + ", ".join(url for url, _ in read.media))
    if read.problems:
        lines.append("Couldn't read: " + "; ".join(read.problems))
    return "\n".join(lines) or "(an empty message)"


def _recent_texts(db: Session, phone: str, before: TextMessage) -> list[tuple[str, str]]:
    """The last texts with this phone before this one, oldest first, as (direction, words). Texts
    still being read (no words yet) are left out."""
    since = datetime.now(timezone.utc) - timedelta(hours=HISTORY_HOURS)
    query = (
        select(TextMessage)
        .where(
            TextMessage.phone == phone,
            TextMessage.id != before.id,
            TextMessage.text != "",
            col(TextMessage.created_at) >= since,
            col(TextMessage.created_at) <= before.created_at,
        )
        .order_by(col(TextMessage.created_at).desc())
        .limit(HISTORY_TEXTS)
    )
    return [(text.direction, text.text) for text in reversed(list(db.exec(query)))]
