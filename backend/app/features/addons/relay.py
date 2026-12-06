"""
Add-on relay: how an assistant on a run uses its Composio add-ons without
holding any of their keys. A run may use the Composio add-ons its token
names that its assistant still has, that are still defined and that are
connected to an account; an add-on that isn't connected yet is never run,
so no call can fall back on some other account of the same service.

Each run gets one Composio session for the studio's Composio user, with
exactly those toolkits, each pinned to its add-on's account, and started
from the owner's saved policy (COMPOSIO_POLICY) when there is one, so
Composio applies the owner's rules (risky tools, approvals) to every call.
The session is made on first use and made again when what it was made
from changes (an add-on taken away or reconnected, a new policy).

Before a call is sent, the studio checks the tool is one of that session's
tools and belongs to one of those add-ons, and that the assistant is under its
hourly limit. A refused call never leaves the studio.
Used by addons/routes.py and assistant_server/addon_tools.py.
"""

import threading
import time
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from app.auth.assistant_write_limit import record_assistant_addon_call
from app.auth.viewer import Viewer
from app.config import settings
from app.features.addons import service as addons_service
from app.features.addons.models import Addon, ComposioSession
from app.features.addons.schemas import AddonCallResult, AddonTool
from app.features.assistants import service as assistants_service
from app.integrations import composio_client
from app.integrations.composio_client import ComposioError, ComposioRefusedError

# A session's tool list is read again after this long.
TOOLS_KEPT_SECONDS = 600
# The toolkit of Composio's own helper tools (search, connecting): never shown, never run here.
COMPOSIO_OWN_TOOLKIT = "composio"

_lock = threading.Lock()
_tools: dict[str, tuple[float, list[dict[str, Any]]]] = {}


class AddonRefusedError(Exception):
    """The call isn't allowed: by the studio before it's sent, or by Composio's policy."""


class AddonUnavailableError(Exception):
    """Composio isn't set up, couldn't be reached, or failed."""


def list_run_tools(db: Session, viewer: Viewer, query: str = "") -> list[AddonTool]:
    """The tools of the caller's run's connected Composio add-ons that Composio's policy allows.
    `query` keeps those whose name or description holds every word."""
    by_toolkit = _connected_by_toolkit(_run_composio_addons(db, viewer))
    if not by_toolkit:
        return []
    words = query.lower().split()
    tools = []
    for tool in _session_tools(_session_for(db, viewer.run_id, by_toolkit)):
        addon = _addon_of(tool, by_toolkit)
        text = f"{tool['slug']} {tool.get('description', '')}".lower()
        if addon is None or not all(word in text for word in words):
            continue
        tools.append(AddonTool(
            tool=tool["slug"],
            addon=addon.name,
            description=tool.get("description", ""),
            input_schema=tool.get("input_parameters") or {},
        ))
    return tools


def call_run_tool(db: Session, viewer: Viewer, tool: str, arguments: dict[str, Any]) -> AddonCallResult:
    """Check the call, then run it in the run's Composio session."""
    addons = _run_composio_addons(db, viewer)
    by_toolkit = _connected_by_toolkit(addons)
    unconnected = [addon.name for addon in addons if not addon.account]
    session_id = _session_for(db, viewer.run_id, by_toolkit) if by_toolkit else None
    known = {item["slug"]: item for item in _session_tools(session_id)} if session_id else {}
    if tool not in known or _addon_of(known[tool], by_toolkit) is None:
        waiting = f" ({', '.join(unconnected)} isn't connected yet)" if unconnected else ""
        raise AddonRefusedError(f"{tool} isn't a tool of this run's add-ons{waiting}; list_addon_tools shows them")
    if not record_assistant_addon_call(viewer.assistant_name):
        raise AddonRefusedError("Hourly add-on call limit reached for this assistant")
    try:
        reply = composio_client.run_in_session(session_id, tool, arguments)
    except ComposioRefusedError as error:
        raise AddonRefusedError(str(error)) from error
    except ComposioError as error:
        raise AddonUnavailableError(str(error)) from error
    error = reply.get("error")
    return AddonCallResult(
        tool=tool, successful=not error and reply.get("result_type", "completed") == "completed", data=reply.get("data"), error=error
    )


def _run_composio_addons(db: Session, viewer: Viewer) -> list[Addon]:
    """The run's Composio add-ons: named in its token, still the assistant's, still defined."""
    if not viewer.is_run:
        raise AddonRefusedError("Add-on tools need a live run token (the one from your run's kit)")
    assistant = assistants_service.get_assistant(db, viewer.assistant_name)
    names = [name for name in (assistant.addons if assistant else []) if viewer.run_allows_addon(name)]
    return [addon for addon in addons_service.find_addons(db, names) if addon.kind == "composio"]


def _connected_by_toolkit(addons: list[Addon]) -> dict[str, Addon]:
    """The connected ones, by toolkit. An assistant has at most one add-on per service (assistants/service.py);
    should two meet anyway, neither is used, so no call can act as the wrong account."""
    by_toolkit: dict[str, Addon] = {}
    shared: set[str] = set()
    for addon in addons:
        if not addon.account:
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
        raise AddonUnavailableError(str(error)) from error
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
        raise AddonUnavailableError(str(error)) from error
    with _lock:
        _tools[session_id] = (now, tools)
    return tools


def forget_session_tools() -> None:
    """Ask Composio afresh next time (tests)."""
    with _lock:
        _tools.clear()
