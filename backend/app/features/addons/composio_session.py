"""
Composio session: how a run's Composio add-ons reach Composio, once the door
(relay.py) has decided a call may go. Each run gets one Composio session for
the studio's Composio user, with exactly its connected Composio add-ons'
toolkits, each pinned to its add-on's account (and started from the saved
policy, COMPOSIO_POLICY, when there is one, as a second guard behind the
owner's picks). The session is made on first use and made again when what it
was made from changes (an add-on taken away or reconnected, a new policy).
An add-on that isn't connected is left out, so no call can fall back on
some other account of the same service.

Used by relay.py only.
"""

import threading
import time
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from app.config import settings
from app.features.addons.models import Addon, ComposioSession
from app.integrations import composio_client
from app.integrations.composio_client import ComposioError, ComposioRefusedError

# A session's tool list is read again after this long.
TOOLS_KEPT_SECONDS = 600
# The toolkit of Composio's own helper tools (search, connecting): never shown, never run here.
COMPOSIO_OWN_TOOLKIT = "composio"

_lock = threading.Lock()
_tools: dict[str, tuple[float, list[dict[str, Any]]]] = {}


class SessionRefusedError(Exception):
    """Composio said no (its policy, or a request it won't take)."""


class SessionUnavailableError(Exception):
    """Composio isn't set up, couldn't be reached, or failed."""


def list_tools(db: Session, run_id: str, addons: list[Addon]) -> list[tuple[Addon, dict[str, Any]]]:
    """Every tool of these Composio add-ons that their connected accounts offer, each with its add-on."""
    by_toolkit = _connected_by_toolkit(addons)
    if not by_toolkit:
        return []
    found = []
    for tool in _session_tools(_session_for(db, run_id, by_toolkit)):
        addon = _addon_of(tool, by_toolkit)
        if addon is not None:
            found.append((addon, tool))
    return found


def run_tool(db: Session, run_id: str, addons: list[Addon], tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Run one tool in the run's session; Composio's reply ({"data", "error", "result_type"})."""
    session_id = _session_for(db, run_id, _connected_by_toolkit(addons))
    try:
        return composio_client.run_in_session(session_id, tool, arguments)
    except ComposioRefusedError as error:
        raise SessionRefusedError(str(error)) from error
    except ComposioError as error:
        raise SessionUnavailableError(str(error)) from error


def _connected_by_toolkit(addons: list[Addon]) -> dict[str, Addon]:
    """The connected ones, by toolkit. An assistant has at most one add-on per service (addons/service.py);
    should two meet anyway, neither is used, so no call can act as the wrong account."""
    by_toolkit: dict[str, Addon] = {}
    shared: set[str] = set()
    for addon in addons:
        if addon.kind != "composio" or not addon.account:
            continue
        if addon.service in by_toolkit:
            shared.add(addon.service)
        by_toolkit[addon.service] = addon
    return {toolkit: addon for toolkit, addon in by_toolkit.items() if toolkit not in shared}


def _addon_of(tool: dict[str, Any], by_toolkit: dict[str, Addon]) -> Addon | None:
    """The add-on a tool of the session belongs to, by its toolkit; Composio's own tools belong to none."""
    toolkit = (tool.get("toolkit") or {}).get("slug", "")
    return None if toolkit == COMPOSIO_OWN_TOOLKIT else by_toolkit.get(toolkit)


def _session_for(db: Session, run_id: str, by_toolkit: dict[str, Addon]) -> str:
    """The run's Composio session, made now if it has none, or none made from these add-ons,
    accounts and policy."""
    accounts = {toolkit: addon.account for toolkit, addon in sorted(by_toolkit.items())}
    made_from = " ".join([*(f"{toolkit}={account}" for toolkit, account in accounts.items()), f"policy={settings.composio_policy}"])
    saved = db.get(ComposioSession, run_id)
    if saved is not None and saved.made_from == made_from:
        return saved.session_id
    try:
        session_id = composio_client.create_session(
            settings.composio_user_id, list(accounts), accounts, settings.composio_policy
        )
    except ComposioError as error:
        raise SessionUnavailableError(str(error)) from error
    if saved is not None:
        saved.session_id, saved.made_from = session_id, made_from
        db.add(saved)
        db.commit()
        return session_id
    db.add(ComposioSession(run_id=run_id, session_id=session_id, made_from=made_from))
    try:
        db.commit()
    except IntegrityError:
        # Another call made it first: use that one.
        db.rollback()
        return db.get(ComposioSession, run_id).session_id
    return session_id


def _session_tools(session_id: str) -> list[dict[str, Any]]:
    now = time.monotonic()
    with _lock:
        kept = _tools.get(session_id)
    if kept and now - kept[0] < TOOLS_KEPT_SECONDS:
        return kept[1]
    try:
        tools = composio_client.list_session_tools(session_id)
    except ComposioError as error:
        raise SessionUnavailableError(str(error)) from error
    with _lock:
        _tools[session_id] = (now, tools)
    return tools


def forget_session_tools() -> None:
    """Ask Composio afresh next time (tests)."""
    with _lock:
        _tools.clear()
