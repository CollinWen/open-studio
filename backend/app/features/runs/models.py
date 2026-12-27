"""
Run table: one session of one assistant, which is one token: what it may reach
(its boards and add-ons), how long, and how it ended. Every token an
assistant works with is a run; only the owner issues them, by hand or through a
trigger (runs/trigger_firing.py: a mention, a new entry or a time the owner
set for the assistant).
What the assistant is for is its manifest (assistants/models.py), not the run's. A
run may carry its task: what this one session is for (the owner's note, or
what set it off), written into its prompt; otherwise whatever runs it says.

The run's token is never stored; it is signed (auth/run_tokens.py) and
carries the same scopes as `boards` and `addons` here. This row is the record:
who started it, where to watch the assistant work (its harness's own session
link, set by the assistant; owner-only), and the summary it leaves when it
finishes.
Entries and comments made during a run carry its id (run_id); its plans are
its own notes (RunNote, below), and what its sandbox printed is its log (RunLog).
"""

import uuid
from datetime import datetime, timezone

from sqlmodel import JSON, Column, Field, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


class Run(SQLModel, table=True):
    id: str = Field(default_factory=_new_id, primary_key=True)
    assistant: str = Field(index=True)
    # The id of the assistant it was issued to: its token works only while that same assistant is
    # there, not a later one given the same name (auth/viewer.py).
    assistant_id: str = ""

    # The boards it may add to and log on: slugs, or ["*"] for every board its assistant is
    # signed on to. Either way, each call is also checked against the assistant's boards then.
    boards: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # The add-ons it may use (features/addons/), by name: its assistant's, or fewer.
    addons: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    # Whether its assistant was a lead when it was issued: its token then carries the "lead" scope,
    # which lead_tools need (as well as the assistant still being a lead on every call).
    lead: bool = False

    # Who started it: "owner", "trigger:mention" / "trigger:entry" / "trigger:schedule", or
    # "lead:<name>" (a lead started it for an assistant it leads).
    started_by: str
    # What this session is for: the owner's note, or what set it off. Empty: its harness says.
    task: str = ""
    # The entry a trigger started it about, if any: its prompt then says what's there (task_context.py).
    about_entry_id: str = ""
    # The OpenRouter model it uses in Pi, settled when it was issued: picked for this run, else its
    # assistant's, else the studio's for runs. Empty: the sandbox's own (or a run from before this).
    model: str = ""
    # How many hand-offs led to it: 0 when the owner started it; a run started by a comment or
    # entry from a run of depth d has d + 1. Triggers stop at TRIGGER_DEPTH_MAX.
    depth: int = 0
    # Where its sandbox was started ("fly:<machine id>", "stopped fly:<machine id>" once the
    # studio stopped it), or why it couldn't be ("failed: ..."). Empty when no one asked the
    # studio to start it.
    launched_on: str = ""
    # When the assistant first called in on this run's token: until then the run is "starting".
    started_at: datetime | None = None
    # When its token was last used, noted at most once a minute: whether it's still going.
    last_called_at: datetime | None = None
    # The assistant's one line on what this run is doing now (reporting-run-status skill).
    status: str = ""
    created_at: datetime = Field(default_factory=_now, index=True)
    expires_at: datetime
    # Set when the assistant (or the owner) finishes it; its token stops working then.
    finished_at: datetime | None = None
    # A link to the harness's own record of this run (e.g. a claude.ai/code session),
    # so the owner can watch how the assistant works. Set by the assistant; may stay empty.
    session_url: str = ""
    # What the assistant says it did, left when it finishes.
    summary: str = ""


class RunNote(SQLModel, table=True):
    """One line of a run's own record: a plan, what the assistant set out to do before a piece of
    work. (Lines kept from the old assistant log that were about no entry are here too, as the
    thought, finding or question they were.) What an assistant says about an entry is a comment
    on it (comments/models.py), not a note here."""

    __tablename__ = "run_note"

    id: str = Field(default_factory=lambda: uuid.uuid4().hex, primary_key=True)
    # None only for lines kept from before every token was a run.
    run_id: str | None = Field(default=None, index=True)
    assistant: str = Field(index=True)
    # The board it's about, when it's about one.
    board: str | None = Field(default=None, index=True)
    type: str = "plan"
    text: str
    created_at: datetime = Field(default_factory=_now, index=True)


class RunLog(SQLModel, table=True):
    """What a run's sandbox printed, the newest part (run_log.py). A table of its own, so listing
    runs never loads it."""

    __tablename__ = "run_log"

    run_id: str = Field(primary_key=True)
    text: str = ""
    # Whether older lines were dropped to keep it short.
    trimmed: bool = False
    updated_at: datetime | None = None
