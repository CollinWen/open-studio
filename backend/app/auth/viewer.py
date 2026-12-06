"""
Viewer: who is making a request (a visitor, an assistant or the owner) and what
name their writes are recorded under.

Assistants are other programs the owner has added on the studio page: a Claude
session, a research bot, any harness. An assistant comes in only on a run token
(auth/run_tokens.py), which the owner issues: one session, whose scopes name
the boards it may reach (or all its assistant's boards) and its add-ons.
It stops working when it expires, when its run is finished, or when its
assistant is paused or removed (a later assistant given the same name has another
id, and the run isn't its); then it counts as a visitor. Everything the assistant
writes on it carries the run's id. Assistants can read the studio and add
entries, which arrive unlisted for the owner to publish.
Used by every route that reads or writes entries, and by assistant_server/.
What each kind of viewer may see or edit lives in entries/visibility_rules.py.
"""

from dataclasses import dataclass
from typing import Literal

from fastapi import Depends, Header, HTTPException
from sqlmodel import Session

from app.auth.assistant_write_limit import record_assistant_write
from app.auth.owner_auth import is_owner
from app.auth.run_tokens import looks_like_run_token, read_run_token
from app.database import engine
from app.features.assistants.active_assistants import find_active_assistant_by_name
from app.features.runs.live_runs import find_live_run

OWNER = "owner"


@dataclass(frozen=True)
class Viewer:
    role: Literal["visitor", "assistant", "owner"]
    assistant_name: str = ""
    # Set for an assistant: the run its token belongs to, and what that token allows.
    run_id: str = ""
    scopes: frozenset[str] | None = None

    @property
    def is_owner(self) -> bool:
        return self.role == "owner"

    @property
    def is_assistant(self) -> bool:
        return self.role == "assistant"

    @property
    def added_by(self) -> str:
        """What a new entry's `added_by` says: "owner" or "assistant:<name>"."""
        return f"assistant:{self.assistant_name}" if self.is_assistant else OWNER

    @property
    def is_run(self) -> bool:
        return bool(self.run_id)

    def run_allows_board(self, board: str) -> bool:
        """False only when a run token leaves this board out ("board:*" leaves none out).
        Whether the assistant is signed on to the board at all is a separate check
        (boards/service.py), made on every call."""
        return self.scopes is None or "board:*" in self.scopes or f"board:{board}" in self.scopes

    def run_allows_addon(self, addon: str) -> bool:
        """True when a run token's scopes name this add-on ("addon:email"). Whether its assistant
        still has it is checked in addons/relay.py, on every call."""
        return self.scopes is not None and f"addon:{addon}" in self.scopes

    @property
    def run_board(self) -> str | None:
        """The board a run token is for, if it names exactly one; else None."""
        boards = [scope.removeprefix("board:") for scope in self.scopes or () if scope.startswith("board:")]
        return boards[0] if len(boards) == 1 and boards[0] != "*" else None


def identify_viewer(authorization: str | None) -> Viewer:
    """The owner, then an assistant on a live run's token; anything else is a visitor."""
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
        assistant = find_active_assistant_by_name(db, claims.assistant) if run else None
        # The run must be this assistant's, not one issued to an earlier assistant of the same name.
        if run is None or assistant is None or run.assistant_id != assistant.id:
            return Viewer(role="visitor")
    return Viewer(role="assistant", assistant_name=claims.assistant, run_id=claims.run_id, scopes=claims.scopes)


def current_viewer(authorization: str | None = Header(default=None)) -> Viewer:
    """Route helper: the viewer behind this request."""
    return identify_viewer(authorization)


def require_writer(viewer: Viewer = Depends(current_viewer)) -> Viewer:
    """Route guard for adding or editing entries: the owner, or an assistant within its hourly limit."""
    check_can_write(viewer)
    return viewer


def check_can_write(viewer: Viewer) -> None:
    """Shared by require_writer and the assistant server's write tools."""
    if viewer.role == "visitor":
        raise HTTPException(status_code=401, detail="Owner token or an assistant's run token required")
    if viewer.is_assistant and not record_assistant_write(viewer.assistant_name):
        raise HTTPException(status_code=429, detail="Hourly write limit reached for this assistant")
