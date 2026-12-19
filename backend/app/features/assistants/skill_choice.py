"""
Skill choice: the studio choosing an assistant's skills from the catalog, so
the owner doesn't pick from hundreds by hand. Everything the assistant is set
up with (what it's for, its manifest, its boards' briefs, its add-ons and the
owner's instructions for each, whether it leads) is written as one text and a
model chooses the skills that fit (skills/skill_chooser.py), each with a
reason. The choice is kept on the assistant and every run gets it, beside the
skills every run gets and the ones the owner gave it by hand; a skill the owner
left out is never chosen.

It's chosen again, in the background, after the owner (or a lead) changes the
assistant's setup, and whenever a run is started or its page is opened while
the choice is stale: made from another setup, catalog or model (its
fingerprint). Without an OpenRouter key, or if the model fails, the assistant
keeps its last choice. With READ_IN_BACKGROUND=false (tests) it's chosen at once.

Used by assistants/service.py and routes.py, runs/service.py and runs/run_kit.py.
"""

import hashlib
import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from sqlmodel import Session

from app.config import settings
from app.database import engine
from app.features.addons import service as addons_service
from app.features.assistants.models import Assistant
from app.features.boards import service as boards_service
from app.features.model_settings.current_models import model_for
from app.features.skills import service as skills_service
from app.features.skills.skill_chooser import choose_skills
from app.integrations import openrouter_http

log = logging.getLogger(__name__)

# How much of each add-on's guide the chooser reads: enough to say what the add-on is for.
GUIDE_START_LENGTH = 400

# One at a time: SQLite takes one writer, and model calls stay a trickle.
_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="skill-choice")
_choosing: set[str] = set()
_choosing_lock = threading.Lock()


def assistant_skill_names(assistant: Assistant) -> list[str]:
    """Its own skills: the owner's, then the studio's choice minus what the owner left out."""
    chosen = [skill["name"] for skill in assistant.chosen_skills if skill["name"] not in assistant.skills_left_out]
    return list(dict.fromkeys([*assistant.skills, *chosen]))


def is_choosing(name: str) -> bool:
    """True while this assistant's skills are queued to be chosen, or being chosen."""
    with _choosing_lock:
        return name in _choosing


def can_choose() -> bool:
    """Whether the studio can ask a model (it has an OpenRouter key)."""
    return openrouter_http.is_configured()


def queue_skill_choice(name: str) -> None:
    """Choose this assistant's skills after the current change, unless the studio can't ask a model."""
    if not can_choose():
        return
    if not settings.read_in_background:
        choose_and_save(name)
        return
    with _choosing_lock:
        if name in _choosing:
            return
        _choosing.add(name)
    _worker.submit(_run_queued, name)


def choose_again_if_stale(db: Session, assistant: Assistant) -> None:
    """Queue a new choice if the last was made from another setup, catalog or model."""
    if can_choose() and assistant.skills_chosen_for != choice_fingerprint(db, assistant):
        queue_skill_choice(assistant.name)


def choose_and_save(name: str) -> None:
    """Choose now and keep the choice, unless the assistant's setup changed meanwhile (that change
    queued a choice of its own) or the model fails (the last choice stays)."""
    with Session(engine) as db:
        assistant = db.get(Assistant, name)
        if assistant is None:
            return
        setup, before = write_setup(db, assistant), choice_fingerprint(db, assistant)
        always = {*skills_service.BASE_SKILLS, skills_service.LEAD_SKILL, *assistant.skills, *assistant.skills_left_out}
    try:
        catalog = [skill for skill in skills_service.list_skills() if skill.name not in always]
        chosen = choose_skills(setup, catalog, settings.skills_chosen_max)
    except Exception:
        log.exception("Couldn't choose skills for %s", name)
        return
    with Session(engine) as db:
        assistant = db.get(Assistant, name)
        if assistant is None or choice_fingerprint(db, assistant) != before:
            return
        assistant.chosen_skills = [{"name": skill.name, "reason": skill.reason} for skill in chosen]
        assistant.skills_chosen_for = before
        assistant.skills_chosen_at = datetime.now(timezone.utc)
        db.add(assistant)
        db.commit()


def choice_fingerprint(db: Session, assistant: Assistant) -> str:
    """A short mark of everything a choice is made from: the setup, the catalog, the model and the
    most it may choose. The owner's own picks and what they left out aren't in it: changing those
    needs no new choice."""
    parts = [write_setup(db, assistant), skills_service.catalog_fingerprint(), model_for("skills"), str(settings.skills_chosen_max)]
    return hashlib.sha256("\n\n".join(parts).encode()).hexdigest()[:16]


def write_setup(db: Session, assistant: Assistant) -> str:
    """The assistant's setup as the chooser reads it."""
    boards = [board for board in boards_service.list_boards(db) if assistant.name in board.assistants]
    addons = addons_service.find_addons(db, [name for name in assistant.addons])
    lines = [
        f"What it's for: {assistant.description or '(not said)'}",
        f"Its manifest (its standing job):\n{assistant.manifest.strip() or '(none yet)'}",
        "Its boards (what each is for):",
        *([f"- {board.slug}: {' '.join(board.description.split()) or '(no brief)'}" for board in boards] or ["- none"]),
        "Its add-ons (its only tools beyond the studio's own: adding, linking and commenting on entries):",
        *([_describe_addon(addon, assistant.addon_instructions.get(addon.name, "")) for addon in addons] or ["- none"]),
    ]
    if assistant.lead:
        lines.append("It is a lead: it sets up and manages other assistants.")
    return "\n".join(lines)


def _describe_addon(addon, instructions: str) -> str:
    guide = " ".join(addon.guide.split())[:GUIDE_START_LENGTH]
    told = f" The owner's instructions: {' '.join(instructions.split())}" if instructions.strip() else ""
    return f"- {addon.name} ({addon.kind}: {addon.service}): {guide}{told}"


def _run_queued(name: str) -> None:
    try:
        choose_and_save(name)
    finally:
        with _choosing_lock:
            _choosing.discard(name)
