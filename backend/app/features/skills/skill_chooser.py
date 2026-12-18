"""
Skill chooser: asks a model which skills in the catalog would help one
assistant do its job, given everything it's set up with (what it's for, its
manifest, its boards' briefs, its add-ons and how the owner wants each used).
Returns each skill it chose with one line on why.

Skills grant nothing (boards and add-ons do), so a skill chosen wrongly costs
only a little of a run's attention; the chooser is told to keep to what the
setup shows the assistant will really do. The model may only choose names in
the catalog; anything else in its reply is dropped.

Knows nothing about assistants' tables: assistants/skill_choice.py writes the
setup as text, calls this, and keeps the result. The model is the owner's pick
for the "skills" job (model_settings/current_models.py).
"""

from dataclasses import dataclass

from app.features.model_settings.current_models import model_for
from app.features.skills.schemas import SkillOut
from app.integrations.llm_client import ask_llm, extract_json

REASON_MAX_LENGTH = 200

SYSTEM_PROMPT = """You set up an assistant that works in a studio: one person's collection of work, split into boards.
You are given the assistant's setup and a catalog of skills (folders of instructions for one kind of work).
Choose the skills that would help this assistant do the work its setup describes.

Rules:
- choose a skill only if the setup shows the assistant will do that kind of work
- a skill for a tool or service the assistant doesn't have is useless: leave it out
- fewer is better; never more than {most}; none is a fine answer
- only names from the catalog, spelled exactly

Return a JSON array, and nothing else: [{{"name": "<skill name>", "reason": "<one short plain sentence: why this assistant needs it>"}}]"""


@dataclass(frozen=True)
class ChosenSkill:
    name: str
    reason: str


def choose_skills(setup: str, catalog: list[SkillOut], most: int) -> list[ChosenSkill]:
    """The catalog's skills this assistant should have, at most `most`, in the model's order.
    Raises whatever the model call raises (the caller keeps the last choice)."""
    if not catalog or most <= 0:
        return []
    lines = [f"- {skill.name}: {' '.join(skill.description.split())}" for skill in catalog]
    user = f"The assistant's setup:\n{setup}\n\nThe catalog:\n" + "\n".join(lines)
    reply = ask_llm(SYSTEM_PROMPT.format(most=most), user, model_for("skills"))
    return _clean_choice(extract_json(reply), {skill.name for skill in catalog}, most)


def _clean_choice(raw: object, names: set[str], most: int) -> list[ChosenSkill]:
    """Only catalog names, once each, with a short reason; at most `most`."""
    if not isinstance(raw, list):
        return []
    chosen: dict[str, ChosenSkill] = {}
    for item in raw:
        name = item.get("name") if isinstance(item, dict) else item
        if not isinstance(name, str) or name.strip() not in names or name.strip() in chosen:
            continue
        reason = item.get("reason", "") if isinstance(item, dict) else ""
        reason = " ".join(str(reason).split())[:REASON_MAX_LENGTH]
        chosen[name.strip()] = ChosenSkill(name.strip(), reason)
    return list(chosen.values())[:most]
