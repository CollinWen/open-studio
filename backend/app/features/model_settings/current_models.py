"""
Current models: the studio's jobs that use a model on OpenRouter, and which
model each uses now: the owner's pick (model_settings table) or, without
one, its default from config.py (TAG_MODEL, SKILL_MODEL, PICTURE_MODEL,
EMBEDDING_MODEL, SANDBOX_MODEL, TEXTING_MODEL, VOICE_MODEL).

Read on every use, so a new pick applies to the next tag, picture, search or
run without a restart. Used by tags/tag_suggester.py, media/picture_reader.py,
entries/enrichment.py, entries/service.py, search/service.py, runs/service.py,
skills/skill_chooser.py and texting/ (conversation.py, message_parts.py).
Listing the choices and saving a pick is service.py.
"""

from collections.abc import Callable
from dataclasses import dataclass

from sqlmodel import Session

from app.config import settings
from app.database import engine
from app.features.model_settings.models import ModelSetting


@dataclass(frozen=True)
class ModelJob:
    name: str
    # What the job does, for the settings page.
    explains: str
    # Which of OpenRouter's models can do it (model_catalog.py): text, vision, audio, embedding or tools.
    needs: str
    default: Callable[[], str]


JOBS: dict[str, ModelJob] = {
    job.name: job
    for job in (
        ModelJob("tags", "Suggests each entry's tags from its words.", "text", lambda: settings.tag_model),
        ModelJob(
            "skills",
            "Chooses each assistant's skills from the catalog, from its manifest, boards and add-ons.",
            "text",
            lambda: settings.skill_model,
        ),
        ModelJob(
            "pictures",
            "Describes each picture in words, so search and Related can use it.",
            "vision",
            lambda: settings.picture_model,
        ),
        ModelJob(
            "embeddings",
            "Turns each entry into its meaning, for search and Related. A new pick reads every entry again.",
            "embedding",
            lambda: settings.embedding_model,
        ),
        ModelJob(
            "runs",
            "The model an assistant's run uses in Pi, unless its page picks another. Empty: the sandbox's own default.",
            "tools",
            lambda: settings.sandbox_model,
        ),
        ModelJob(
            "texting",
            "Talks with you when you text the studio, and does what you ask with the studio's tools.",
            "tools",
            lambda: settings.texting_model,
        ),
        ModelJob(
            "voice",
            "Writes down a voice memo you text the studio, so it can act on what you said.",
            "audio",
            lambda: settings.voice_model,
        ),
    )
}


def model_for(job: str) -> str:
    """The model this job uses now."""
    with Session(engine) as db:
        picked = db.get(ModelSetting, job)
    return picked.model if picked else JOBS[job].default()
