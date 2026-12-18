"""
Add-on tables: every capability the studio can give its assistants, defined
once, and the Composio session each run uses for its Composio add-ons.

An add-on has a name assistants are given it by, where it comes from (the
sandbox's own web, code, git or browser; or a Composio toolkit, which the studio
runs for the assistant), the account it acts as (or, for git, the repositories it reaches), and its guide: what it is,
what it's for and how it works, which goes into each run's AGENTS.md.
Which assistants use an add-on is kept on the assistant (assistants/models.py,
Assistant.addons), with any instructions meant for that assistant alone.
"""

from datetime import datetime, timezone

from sqlmodel import JSON, Column, Field, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Addon(SQLModel, table=True):
    # Short, lowercase, how assistants are given it ("email", "web-search").
    name: str = Field(primary_key=True)
    # "sandbox": one of the sandbox's own tools, which its harness allows or not
    #   (service: web, code, github or browser; sandbox_addons.py);
    # "composio": a Composio toolkit the studio runs for the assistant (service: its slug, e.g. gmail).
    kind: str
    service: str
    # For a Composio add-on: the connected account it acts as ("ca_..."); empty until connected.
    account: str = ""
    # What it is, what it's for and how it works, in markdown, for the assistant to read.
    guide: str = ""
    # For a github add-on: the repositories ("owner/name") its runs get a short-lived token for,
    # from the studio's GitHub App (addons/github_access.py). Empty: the sandbox's own credentials.
    repositories: list[str] = Field(default_factory=list, sa_column=Column(JSON))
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
