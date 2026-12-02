"""
Agent table: every agent the owner has let into the studio (a Claude session,
a research bot, any harness), whether it may work right now, and what it says
it's doing.

An agent has no token of its own: it works on run tokens the owner issues,
one per session (features/runs/). Which boards an agent
may add to is kept on the board (boards/models.py, Board.agents); its own
short id, its manifest (its standing job), its skills, the add-ons it uses
(defined once for the studio, addons/models.py) and the owner's
instructions for each are kept here, and its triggers (what starts a run for it on its
own) in their own table below. What it's doing now is its runs' status, not its own.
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

    # A paused agent can still read, like any visitor, but can't add or log anything.
    active: bool = True


    # The last time it called the studio, so the studio can say who is around.
    last_seen_at: datetime | None = None

    created_at: datetime = Field(default_factory=_now)


# What can start a run: a comment addressed to the agent, a new entry on its boards, or a time.
TRIGGER_KINDS = ("mention", "entry", "schedule")


class AgentTrigger(SQLModel, table=True):
    """One condition the owner set that starts a run for an agent on its own (runs/trigger_firing.py),
    and how the agent should respond when it does. Removed with its agent."""

    __tablename__ = "agent_trigger"

    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:10], primary_key=True)
    agent: str = Field(foreign_key="agent.name", ondelete="CASCADE", index=True)
    kind: str
    # Only on these boards (of the agent's own); empty: any of its boards.
    boards: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # Only from these writers ("owner", agent names), for a mention or a new entry; empty: anyone.
    from_authors: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # For a new entry: only with one of these tags (as saved; suggested tags come later). Empty: any.
    tags: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # For a schedule: the days (0 is Monday) and the time, "HH:MM" in UTC.
    days: list[int] = Field(default_factory=list, sa_column=Column(JSON))
    time: str = ""
    # How the agent should respond, in the owner's words: written into the run's task.
    instructions: str = ""
    active: bool = True
    last_fired_at: datetime | None = None
    created_at: datetime = Field(default_factory=_now)
