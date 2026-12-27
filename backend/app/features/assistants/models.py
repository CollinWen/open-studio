"""
Assistant table: every assistant the owner has let into the studio (a Claude session,
a research bot, any harness), whether it may work right now, and what it says
it's doing.

An assistant has no token of its own: it works on run tokens the owner issues,
one per session (features/runs/). Which boards an assistant
may add to is kept on the board (boards/models.py, Board.assistants); its own
short id, its manifest (its standing job), its skills (the owner's and the
studio's choice), the add-ons it uses
(defined once for the studio, addons/models.py) and the owner's
instructions for each, and the lessons it saved for itself are kept here, and its triggers (what starts a run for it on its
own) in their own table below. What it's doing now is its runs' status, not its own.
A lead's grant, and which lead manages an assistant, are kept here too
(assistants/lead_rules.py).
"""

import uuid
from datetime import datetime, timezone

from sqlmodel import JSON, Column, Field, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return uuid.uuid4().hex[:8]


class Assistant(SQLModel, table=True):
    # Short, lowercase, used in links and in an entry's added_by ("assistant:scout").
    name: str = Field(primary_key=True)

    # Its own short id, shown beside its name and never changed. Its runs belong to this id,
    # so a later assistant given the same name starts with none of them (auth/viewer.py).
    id: str = Field(default_factory=_new_id, unique=True, index=True)

    # One line on what it's for, in the owner's words, for the assistant lists.
    description: str = ""

    # Its standing job, in the owner's words, written into every run's prompt:
    # its objective, what it focuses on (and doesn't), which add-ons it uses for
    # what, and what it hands back. Explains its work; grants nothing (boards and
    # add-ons do). What to do in one session is told to it by its harness instead.
    manifest: str = ""

    # The skills the owner gave it by hand, by name (folders in the assistant resources, e.g.
    # "gathering-sources"); every run's sandbox gets them.
    skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    # The skills the studio chose for it from the catalog (assistants/skill_choice.py), each
    # {"name", "reason"}: every run gets these too, beside the owner's. Chosen again when its
    # setup or the catalog changes; `skills_chosen_for` marks what this choice was made from.
    chosen_skills: list[dict] = Field(default_factory=list, sa_column=Column(JSON))
    skills_chosen_for: str = ""
    skills_chosen_at: datetime | None = None
    # Skills the owner took off it: never chosen for it again until the owner gives them back.
    skills_left_out: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    # The add-ons it uses, by name ("email", "web"); a run gets these or fewer.
    addons: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    # The owner's instructions for this assistant, by add-on name, in markdown: how they want it
    # used here, beside the add-on's own guide. Both go into each run's AGENTS.md.
    addon_instructions: dict = Field(default_factory=dict, sa_column=Column(JSON))

    # What it has learned about how to work here, saved by itself for its later runs
    # (assistants/lessons.py), each {"id", "text", "because", "run_id", "saved_at"}.
    lessons: list[dict] = Field(default_factory=list, sa_column=Column(JSON))

    # A paused assistant can still read, like any visitor, but can't add or log anything.
    active: bool = True

    # Its lead grant (assistants/lead_rules.py): whether the owner has made it a lead now, the boards
    # it leads (of its own) and what it may do there ("create", "change", "give", "triggers",
    # "runs", "pause", "remove"). Turned off, its tools stop and its assistants go back to the owner.
    lead: bool = False
    lead_boards: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    lead_can: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    # The id of the lead that manages it, if one does (it made it, or the owner handed it over);
    # and who made it: "owner", or the id of the lead that did.
    led_by: str = ""
    created_by: str = "owner"

    # The last time it called the studio, so the studio can say who is around.
    last_seen_at: datetime | None = None

    created_at: datetime = Field(default_factory=_now)


# What can start a run: a comment addressed to the assistant, a new entry on its boards, or a time.
TRIGGER_KINDS = ("mention", "entry", "schedule")


class AssistantTrigger(SQLModel, table=True):
    """One condition the owner set that starts a run for an assistant on its own (runs/trigger_firing.py),
    and how the assistant should respond when it does. Removed with its assistant."""

    __tablename__ = "assistant_trigger"

    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:10], primary_key=True)
    assistant: str = Field(foreign_key="assistant.name", ondelete="CASCADE", index=True)
    kind: str
    # Only on these boards (of the assistant's own); empty: any of its boards.
    boards: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # Only from these writers ("owner", assistant names), for a mention or a new entry; empty: anyone.
    from_authors: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # For a new entry: only with one of these tags (as saved; suggested tags come later). Empty: any.
    tags: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # For a schedule: the days (0 is Monday) and the time, "HH:MM" in UTC.
    days: list[int] = Field(default_factory=list, sa_column=Column(JSON))
    time: str = ""
    # How the assistant should respond, in the owner's words: written into the run's task.
    instructions: str = ""
    active: bool = True
    last_fired_at: datetime | None = None
    created_at: datetime = Field(default_factory=_now)
