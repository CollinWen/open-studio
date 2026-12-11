"""
Add-on relay: the studio's door. Every call a run makes to an add-on action
(the studio's own search and read, or a Composio service's tools) comes
through here, is checked against the owner's pick for that action on its
assistant (on, ask or off; addons/action_picks.py), and gets one line on the
run's record (call_record.py), whatever came of it:

  off    refused before anything is sent, and never listed to the run
  ask    kept as "waiting" until the owner approves (the studio runs it then,
         as the run) or declines it on the run's page
  on     run now: by the studio itself (studio_tools.py) or in the run's
         Composio session (composio_session.py)

A run may use only its door add-ons that its token names, its assistant still
has and are still defined; picks are read on every call, so a change applies
at once. The assistant never holds a key. Used by addons/routes.py and
assistant_server/addon_tools.py.
"""

from dataclasses import dataclass
from typing import Any

from sqlmodel import Session

from app.auth.assistant_write_limit import record_assistant_addon_call
from app.auth.viewer import Viewer
from app.features.addons import call_record, composio_session, studio_tools
from app.features.addons import service as addons_service
from app.features.addons.action_picks import ASK, OFF, pick_for
from app.features.addons.models import Addon, AddonCall
from app.features.addons.schemas import AddonCallResult, AddonTool
from app.features.assistants import service as assistants_service
from app.features.assistants.models import Assistant
from app.features.runs import service as runs_service

# The add-ons whose actions go through this door (the sandbox's own are the harness's).
DOOR_KINDS = ("studio", "composio")
WAITING_MESSAGE = (
    "Waiting for the owner to approve it. Carry on with other work; get_addon_call(call_id) shows "
    "how it went, and its result once it has run."
)


class AddonRefusedError(Exception):
    """The call isn't allowed: by the owner's picks, the run, or Composio's policy."""


class AddonUnavailableError(Exception):
    """The service isn't set up, couldn't be reached, or failed."""


class AnswerNotAllowedError(Exception):
    """Only a waiting call can be approved or declined."""


@dataclass
class _Caller:
    run_id: str
    assistant: Assistant
    # Its door add-ons: named in its run, still its assistant's, still defined.
    addons: list[Addon]


def list_run_tools(db: Session, viewer: Viewer, query: str = "") -> list[AddonTool]:
    """The actions the caller's run may call (picked on or ask), each with what it takes.
    `query` keeps those whose name or description holds every word."""
    caller = _caller(db, viewer)
    words = query.lower().split()
    tools = []
    for addon, tool in _offered(db, caller):
        pick = pick_for(caller.assistant.addon_picks, addon.name, tool["slug"])
        text = f"{tool['slug']} {tool.get('description', '')}".lower()
        if pick == OFF or not all(word in text for word in words):
            continue
        tools.append(AddonTool(
            tool=tool["slug"], addon=addon.name, description=tool.get("description", ""),
            input_schema=tool.get("input_parameters") or {}, needs_approval=pick == ASK,
        ))
    return tools


def call_run_tool(db: Session, viewer: Viewer, tool: str, arguments: dict[str, Any]) -> AddonCallResult:
    """Check the call against the owner's pick, record it, and run it now, hold it, or refuse it."""
    caller = _caller(db, viewer)
    addon = _addon_with_action(caller, tool)
    pick = pick_for(caller.assistant.addon_picks, addon.name, tool) if addon else OFF

    def record(state: str, reason: str = "") -> AddonCall:
        return call_record.record_call(
            db, caller.run_id, caller.assistant.id, caller.assistant.name, addon.name if addon else "", tool, arguments, state, reason
        )

    if pick == OFF:
        reason = "not one of this run's actions: the owner has it off, or it isn't an add-on's (list_addon_tools shows them)"
        record("refused", reason)
        raise AddonRefusedError(f"{tool} is {reason}")
    if not record_assistant_addon_call(caller.assistant.name):
        record("refused", "hourly add-on call limit reached")
        raise AddonRefusedError("Hourly add-on call limit reached for this assistant")
    if pick == ASK:
        call = record("waiting")
        return AddonCallResult(tool=tool, call_id=call.id, state="waiting", successful=False, data={"message": WAITING_MESSAGE})
    call = record("failed", "it didn't finish")  # until it has run, so a crash still leaves its line
    return _run(db, call, addon, caller.addons)


def answer_call(db: Session, call: AddonCall, approve: bool, reason: str = "") -> AddonCall:
    """The owner's answer to a waiting call: run it now, as its run, or decline it."""
    if call.state != "waiting":
        raise AnswerNotAllowedError(f"This call is {call.state}, not waiting")
    call_record.mark_answered(call)
    if not approve:
        return call_record.set_outcome(db, call, "declined", reason.strip() or "the owner declined it")
    run = runs_service.get_run(db, call.run_id)
    assistant = assistants_service.get_assistant_by_id(db, call.assistant_id)
    if run is None or not runs_service.is_live(run) or assistant is None or not assistant.active:
        return call_record.set_outcome(db, call, "refused", "its run has ended (or its assistant is paused)")
    addons = _door_addons(db, [name for name in assistant.addons if name in run.addons])
    addon = next((one for one in addons if one.name == call.addon), None)
    if addon is None:
        return call_record.set_outcome(db, call, "refused", "its run no longer has this add-on")
    try:
        _run(db, call, addon, addons, keep_result=True)
    except (AddonRefusedError, AddonUnavailableError):
        pass  # the outcome is on the call
    return call


def get_run_call(db: Session, viewer: Viewer, call_id: str) -> AddonCall:
    """One of the caller's run's own calls, to see how a waiting one went."""
    call = call_record.get_call(db, call_id)
    if not viewer.is_run or call is None or call.run_id != viewer.run_id:
        raise AddonRefusedError("No such call on this run")
    return call


def _run(db: Session, call: AddonCall, addon: Addon, addons: list[Addon], keep_result: bool = False) -> AddonCallResult:
    """Run a checked call, put its outcome on its line, and give it back."""
    def failed(state: str, reason: str) -> None:
        call_record.set_outcome(db, call, state, reason)

    if addon.kind == "studio":
        try:
            data = studio_tools.run_tool(addon.service, call.tool, call.arguments)
        except studio_tools.StudioToolError as error:
            failed("failed", str(error))
            return AddonCallResult(tool=call.tool, call_id=call.id, state="failed", successful=False, error=str(error))
        call_record.set_outcome(db, call, "done", result=data if keep_result else None)
        return AddonCallResult(tool=call.tool, call_id=call.id, state="done", successful=True, data=data)

    composio = [one for one in addons if one.kind == "composio"]
    try:
        offered = {tool["slug"] for one, tool in composio_session.list_tools(db, call.run_id, composio) if one.name == addon.name}
        if call.tool not in offered:
            reason = f"{addon.name} doesn't offer {call.tool} (is it connected?)"
            failed("refused", reason)
            raise AddonRefusedError(reason)
        reply = composio_session.run_tool(db, call.run_id, composio, call.tool, call.arguments)
    except composio_session.SessionRefusedError as error:
        failed("refused", str(error))
        raise AddonRefusedError(str(error)) from error
    except composio_session.SessionUnavailableError as error:
        failed("failed", str(error))
        raise AddonUnavailableError(str(error)) from error
    error = reply.get("error")
    worked = not error and reply.get("result_type", "completed") == "completed"
    call_record.set_outcome(
        db, call, "done" if worked else "failed", "" if worked else str(error or "it didn't complete"),
        result=reply.get("data") if keep_result else None,
    )
    return AddonCallResult(
        tool=call.tool, call_id=call.id, state="done" if worked else "failed", successful=worked, data=reply.get("data"), error=error
    )


def _caller(db: Session, viewer: Viewer) -> _Caller:
    if not viewer.is_run:
        raise AddonRefusedError("Add-on tools need a live run token (the one from your run's kit)")
    assistant = assistants_service.get_assistant(db, viewer.assistant_name)
    if assistant is None:
        raise AddonRefusedError("This run's assistant is gone")
    names = [name for name in assistant.addons if viewer.run_allows_addon(name)]
    return _Caller(viewer.run_id, assistant, _door_addons(db, names))


def _door_addons(db: Session, names: list[str]) -> list[Addon]:
    return [addon for addon in addons_service.find_addons(db, names) if addon.kind in DOOR_KINDS]


def _offered(db: Session, caller: _Caller) -> list[tuple[Addon, dict[str, Any]]]:
    """Every action the caller's door add-ons offer. Composio is asked only about add-ons with an
    action picked, so an assistant with all of one off never reaches it."""
    found = [(addon, tool) for addon in caller.addons if addon.kind == "studio" for tool in studio_tools.tools_of(addon.service)]
    picked = [addon for addon in caller.addons if addon.kind == "composio" and caller.assistant.addon_picks.get(addon.name)]
    if picked:
        try:
            found += composio_session.list_tools(db, caller.run_id, picked)
        except composio_session.SessionUnavailableError as error:
            raise AddonUnavailableError(str(error)) from error
    return found


def _addon_with_action(caller: _Caller, tool: str) -> Addon | None:
    """The caller's add-on this action belongs to: a studio one that has it, or the Composio one
    whose picks name it (an action no pick names is off, whichever add-on it is)."""
    for addon in caller.addons:
        if addon.kind == "studio" and any(item["slug"] == tool for item in studio_tools.tools_of(addon.service)):
            return addon
    for addon in caller.addons:
        if addon.kind == "composio" and tool in (caller.assistant.addon_picks.get(addon.name) or {}):
            return addon
    return None
