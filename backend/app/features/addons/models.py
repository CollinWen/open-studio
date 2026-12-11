"""
Add-on tables: every capability the studio can give its assistants, defined
once; the record of every call a run makes through the studio's door; and the
Composio session each run uses for its Composio add-ons.

An add-on has a name assistants are given it by, where it comes from (the
sandbox's own web, code or git; the studio's own search and read; or a
Composio toolkit), the account it acts as, and its guide: what it is, what
it's for and how it works, which goes into each run's AGENTS.md. Which
assistants use an add-on is kept on the assistant (assistants/models.py,
Assistant.addons), with its picks for each action (on, ask or off) and any
instructions meant for that assistant alone.
"""

import uuid

from datetime import datetime, timezone

from sqlmodel import JSON, Column, Field, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


class Addon(SQLModel, table=True):
    # Short, lowercase, how assistants are given it ("email", "web-search").
    name: str = Field(primary_key=True)
    # "sandbox": one of the sandbox's own tools, which its harness allows or not
    #   (service: web, code or github);
    # "studio": one of the studio's own tools, run with its own keys (service: search or read);
    # "composio": a Composio toolkit the studio runs for the assistant (service: its slug, e.g. gmail).
    kind: str
    service: str
    # For a Composio add-on: the connected account it acts as ("ca_..."); empty until connected.
    account: str = ""
    # What it is, what it's for and how it works, in markdown, for the assistant to read.
    guide: str = ""
    created_at: datetime = Field(default_factory=_now)


class ComposioSession(SQLModel, table=True):
    """The Composio session a run's Composio add-ons go through, made on first use and made
    again whenever what it was made from changes."""

    run_id: str = Field(primary_key=True)
    session_id: str
    # What the session was made from: each toolkit with its account, and the policy
    # (addons/relay.py). A run whose add-ons, accounts or policy changed gets a new session.
    made_from: str = ""
    created_at: datetime = Field(default_factory=_now)


class AddonCall(SQLModel, table=True):
    """One call a run made to an add-on action through the studio, whatever came of it: the
    run's record (addons/call_record.py), shown to the owner on the run's and the add-on's pages."""

    id: str = Field(default_factory=_new_id, primary_key=True)
    run_id: str = Field(index=True)
    # The assistant by its id (as its runs are) and by name, as it was when it called.
    assistant_id: str = ""
    assistant: str = ""
    addon: str = Field(index=True)
    tool: str
    arguments: dict = Field(default_factory=dict, sa_column=Column(JSON))
    # "done", "failed" (it ran, and the service said no), "refused" (the studio didn't send it),
    # "waiting" (an "ask" action, waiting on the owner) or "declined" (the owner said no).
    state: str = Field(index=True)
    # Why it was refused, declined or failed, in words; empty when it went through.
    reason: str = ""
    # What came back, kept only for a call the owner approved later, so its run can fetch it.
    result: dict | list | str | None = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=_now, index=True)
    # When the owner approved or declined it ("waiting" calls only).
    answered_at: datetime | None = None
