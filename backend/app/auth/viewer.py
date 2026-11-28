"""
Viewer: who is making a request (a visitor, an agent or the owner) and what
name their writes are recorded under.

Agents are other programs the owner has added on the studio page: a Claude
session, a research bot, any harness. An agent comes in only on a run token
(auth/run_tokens.py), which the owner issues: one session, whose scopes name
the boards it may reach (or all its agent's boards) and its add-ons.
It stops working when it expires, when its run is finished, or when its
agent is paused or removed (a later agent given the same name has another
id, and the run isn't its); then it counts as a visitor. Everything the agent
writes on it carries the run's id. Agents can read the studio and add
entries, which arrive unlisted for the owner to publish.
Used by every route that reads or writes entries, and by agent_server/.
What each kind of viewer may see or edit lives in entries/visibility_rules.py.
"""

from dataclasses import dataclass
from typing import Literal

from fastapi import Depends, Header, HTTPException
from sqlmodel import Session

from app.auth.agent_write_limit import record_agent_write
from app.auth.owner_auth import is_owner
from app.auth.run_tokens import looks_like_run_token, read_run_token
from app.database import engine
from app.features.agents.active_agents import find_active_agent_by_name
from app.features.runs.live_runs import find_live_run

OWNER = "owner"


@dataclass(frozen=True)
class Viewer:
    role: Literal["visitor", "agent", "owner"]
    agent_name: str = ""
    # Set for an agent: the run its token belongs to, and what that token allows.
    run_id: str = ""
    scopes: frozenset[str] | None = None

    @property
    def is_owner(self) -> bool:
        return self.role == "owner"

    @property
    def is_agent(self) -> bool:
        return self.role == "agent"

    @property
    def added_by(self) -> str:
        """What a new entry's `added_by` says: "owner" or "agent:<name>"."""
        return f"agent:{self.agent_name}" if self.is_agent else OWNER

    @property
    def is_run(self) -> bool:
        return bool(self.run_id)

    def run_allows_board(self, board: str) -> bool:
        """False only when a run token leaves this board out ("board:*" leaves none out).
        Whether the agent is signed on to the board at all is a separate check
        (boards/service.py), made on every call."""
        return self.scopes is None or "board:*" in self.scopes or f"board:{board}" in self.scopes

    def run_allows_addon(self, addon: str) -> bool:
        """True when a run token's scopes name this add-on ("addon:email"). Whether its agent
        still has it is checked in addons/relay.py, on every call."""
        return self.scopes is not None and f"addon:{addon}" in self.scopes

    @property
    def run_board(self) -> str | None:
        """The board a run token is for, if it names exactly one; else None."""
        boards = [scope.removeprefix("board:") for scope in self.scopes or () if scope.startswith("board:")]
        return boards[0] if len(boards) == 1 and boards[0] != "*" else None


def identify_viewer(authorization: str | None) -> Viewer:
    """The owner, then an agent on a live run's token; anything else is a visitor."""
    if is_owner(authorization):
        return Viewer(role="owner")
    supplied = (authorization or "").removeprefix("Bearer ").strip()
    if looks_like_run_token(supplied):
        return _run_viewer(supplied)
    return Viewer(role="visitor")


def _run_viewer(token: str) -> Viewer:
    claims = read_run_token(token)
    if claims is None:
        return Viewer(role="visitor")
    with Session(engine) as db:
        run = find_live_run(db, claims.run_id)
        agent = find_active_agent_by_name(db, claims.agent) if run else None
        # The run must be this agent's, not one issued to an earlier agent of the same name.
        if run is None or agent is None or run.agent_id != agent.id:
            return Viewer(role="visitor")
    return Viewer(role="agent", agent_name=claims.agent, run_id=claims.run_id, scopes=claims.scopes)


def current_viewer(authorization: str | None = Header(default=None)) -> Viewer:
    """Route helper: the viewer behind this request."""
    return identify_viewer(authorization)


def require_writer(viewer: Viewer = Depends(current_viewer)) -> Viewer:
    """Route guard for adding or editing entries: the owner, or an agent within its hourly limit."""
    check_can_write(viewer)
    return viewer


def check_can_write(viewer: Viewer) -> None:
    """Shared by require_writer and the agent server's write tools."""
    if viewer.role == "visitor":
        raise HTTPException(status_code=401, detail="Owner token or an agent's run token required")
    if viewer.is_agent and not record_agent_write(viewer.agent_name):
        raise HTTPException(status_code=429, detail="Hourly write limit reached for this agent")
