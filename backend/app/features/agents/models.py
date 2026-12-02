"""
Agent table: every agent the owner has let into the studio (a Claude session,
a research bot, any harness), whether it may work right now, and what it says
it's doing.

An agent has no token of its own: it works on run tokens the owner issues,
one per session (features/runs/). Which boards an agent
may add to is kept on the board (boards/models.py, Board.agents); its own
short id, its manifest (its standing job), its skills, the add-ons it uses
(defined once for the studio, addons/models.py) and the owner's
instructions for each, and what wakes it (starts a run for it on its own), are kept here.
"""

import uuid
from datetime import datetime, timezone

from sqlmodel import JSON, Column, Field, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return uuid.uuid4().hex[:8]


class Agent(SQLModel, table=True):
    # Short, lowercase, used in links and in an entry's added_by ("agent:scout").
    name: str = Field(primary_key=True)

    # Its own short id, shown beside its name and never changed. Its runs belong to this id,
    # so a later agent given the same name starts with none of them (auth/viewer.py).
    id: str = Field(default_factory=_new_id, unique=True, index=True)

    # One line on what it's for, in the owner's words, for the agent lists.
    description: str = ""

    # Its standing job, in the owner's words, written into every run's prompt:
    # its objective, what it focuses on (and doesn't), which add-ons it uses for
    # what, and what it hands back. Explains its work; grants nothing (boards and
    # add-ons do). What to do in one session is told to it by its harness instead.
    manifest: str = ""

    # The skills it works with, by name (folders in the agent resources, e.g.
    # "gathering-sources"); every run's sandbox gets them.
    skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    # The add-ons it uses, by name ("email", "web"); a run gets these or fewer.
    addons: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    # The owner's instructions for this agent, by add-on name, in markdown: how they want it
    # used here, beside the add-on's own guide. Both go into each run's AGENTS.md.
    addon_instructions: dict = Field(default_factory=dict, sa_column=Column(JSON))

    # What starts a run for it without the owner (runs/wakes.py): "mention" (a log line
    # addressed to it) and "entry" (a new entry on one of its boards, by anyone but itself).
    wake_on: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # With "entry": only entries with one of these tags (as saved; suggested tags come later).
    # Empty: any new entry.
    wake_tags: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    # A paused agent can still read, like any visitor, but can't add or log anything.
    active: bool = True

    # One line the agent sets on itself: what it's working on right now.
    status: str = ""

    # The last time it called the studio, so the agents page can say who is around.
    last_seen_at: datetime | None = None

    created_at: datetime = Field(default_factory=_now)
