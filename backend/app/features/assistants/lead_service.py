"""
Lead service: a lead acting on the assistants it leads, through its tools
(assistant_server/lead_tools.py): seeing its grant, adding an assistant
(it arrives paused, led by the lead), changing what one is for, its boards
and add-ons, its triggers, starting a run for it on the launcher, pausing
it and removing one it made. Each is checked by lead_rules.py on every call
and, once done, written on the lead's run (a "change" note) for the owner.

A run a lead starts is short (TRIGGER_RUN_MINUTES), on the boards both lead
and assistant share, with only the add-ons both have (lead_rules.py), one
hand-off deeper than the lead's own run (none past TRIGGER_DEPTH_MAX), at
most one live and TRIGGER_RUNS_PER_DAY a day per assistant, like a
triggered run.

The owner's own changes (and the lead grant itself) are in service.py.
"""

from datetime import datetime, timedelta, timezone

from sqlmodel import Session

from app.auth.viewer import Viewer
from app.config import settings
from app.features.assistants import lead_rules, service, triggers
from app.features.assistants.lead_rules import LeadNotAllowedError
from app.features.assistants.models import Assistant, AssistantTrigger
from app.features.assistants.schemas import (
    AssistantCreate,
    AssistantUpdate,
    LeadAssistant,
    LeadChange,
    LeadOut,
    TriggerCreate,
    TriggerUpdate,
)
from app.features.runs import launcher, run_notes
from app.features.runs import service as runs_service
from app.features.runs.models import Run
from app.integrations import fly_machines

STARTED_BY_LEAD = "lead:"


def find_lead(db: Session, viewer: Viewer) -> Assistant:
    """The lead behind this call: a run with the "lead" scope, whose assistant is a lead now."""
    if not viewer.is_run or lead_rules.LEAD_SCOPE not in (viewer.scopes or ()):
        raise LeadNotAllowedError("Only a lead's run can do this: your run has no lead scope")
    lead = service.get_assistant(db, viewer.assistant_name)
    if lead is None or not lead.lead:
        raise LeadNotAllowedError("You aren't a lead now: the owner has turned your lead grant off")
    return lead


def describe_lead(db: Session, viewer: Viewer) -> LeadOut:
    lead = find_lead(db, viewer)
    run = runs_service.get_run(db, viewer.run_id)
    can = {name: what for name, what in lead_rules.LEAD_CAPABILITIES.items() if name in lead.lead_can}
    cannot = {name: what for name, what in lead_rules.LEAD_CAPABILITIES.items() if name not in lead.lead_can}
    return LeadOut(
        name=lead.name,
        boards=_leads(db, viewer, lead),
        can=can,
        cannot=cannot,
        addons=lead.addons,
        assistants=[_describe_led(db, one) for one in lead_rules.led_by(db, lead)],
        run_minutes=settings.trigger_run_minutes,
        runs_per_day=settings.trigger_runs_per_day,
        depth_max=settings.trigger_depth_max,
        depth=run.depth if run else 0,
    )


def create_led(db: Session, viewer: Viewer, data: AssistantCreate) -> LeadAssistant:
    lead = _lead_who_can(db, viewer, "create")
    leads = _leads(db, viewer, lead)
    if not data.boards:
        raise LeadNotAllowedError(f"Give it at least one of the boards you lead: {', '.join(leads)}")
    lead_rules.check_boards_change([], data.boards, leads)
    lead_rules.check_addons_change(lead, [], data.addons)
    lead_rules.check_picks_given(lead, data.addon_picks)
    assistant = service.create_assistant(db, data)
    assistant.led_by, assistant.created_by, assistant.active = lead.id, lead.id, False
    db.add(assistant)
    db.commit()
    _note(db, viewer, f"Added @{assistant.name} (paused) on {', '.join(data.boards)}.")
    return _describe_led(db, assistant)


def change_led(db: Session, viewer: Viewer, name: str, changes: LeadChange) -> LeadAssistant:
    fields = changes.model_dump(exclude_unset=True)
    lead = _lead_who_can(db, viewer, *(["change"] if {"description", "manifest", "skills"} & set(fields) else []),
                         *(["give"] if {"boards", "addons", "addon_instructions", "addon_picks"} & set(fields) else []))
    assistant = lead_rules.find_led(db, lead, name)
    if "boards" in fields:
        lead_rules.check_boards_change(service.assistant_boards(db, assistant), fields["boards"], _leads(db, viewer, lead))
    if "addons" in fields:
        lead_rules.check_addons_change(lead, assistant.addons, fields["addons"])
    if "addon_instructions" in fields:
        changed = {key for key in {*fields["addon_instructions"], *assistant.addon_instructions}
                   if fields["addon_instructions"].get(key) != assistant.addon_instructions.get(key)}
        lead_rules.check_addons_change(lead, [], sorted(changed))
    if "addon_picks" in fields:
        lead_rules.check_picks_given(lead, fields["addon_picks"])
    service.update_assistant(db, assistant, AssistantUpdate(**fields))
    _note(db, viewer, f"Changed @{name}'s {', '.join(fields) or 'nothing'}.")
    return _describe_led(db, assistant)


def set_led_paused(db: Session, viewer: Viewer, name: str, paused: bool) -> LeadAssistant:
    assistant = lead_rules.find_led(db, _lead_who_can(db, viewer, "pause"), name)
    service.update_assistant(db, assistant, AssistantUpdate(active=not paused))
    _note(db, viewer, f"{'Paused' if paused else 'Resumed'} @{name}.")
    return _describe_led(db, assistant)


def remove_led(db: Session, viewer: Viewer, name: str) -> None:
    lead = _lead_who_can(db, viewer, "remove")
    assistant = lead_rules.find_led(db, lead, name)
    if assistant.created_by != lead.id:
        raise LeadNotAllowedError(f"The owner handed you @{name}; you may only remove assistants you created")
    service.remove_assistant(db, assistant)
    _note(db, viewer, f"Removed @{name}.")


def add_led_trigger(db: Session, viewer: Viewer, name: str, data: TriggerCreate) -> AssistantTrigger:
    lead = _lead_who_can(db, viewer, "triggers")
    assistant = lead_rules.find_led(db, lead, name)
    data.boards = _trigger_boards(db, viewer, lead, assistant, data.boards)
    trigger = triggers.add_trigger(db, assistant.name, data)
    _note(db, viewer, f"Added a {data.kind} trigger to @{name} on {', '.join(data.boards)}.")
    return trigger


def change_led_trigger(db: Session, viewer: Viewer, trigger_id: str, changes: TriggerUpdate) -> AssistantTrigger:
    lead = _lead_who_can(db, viewer, "triggers")
    trigger, assistant = _led_trigger(db, lead, trigger_id)
    if changes.boards is not None:
        changes.boards = _trigger_boards(db, viewer, lead, assistant, changes.boards)
    trigger = triggers.update_trigger(db, trigger, changes)
    _note(db, viewer, f"Changed @{assistant.name}'s {trigger.kind} trigger ({', '.join(changes.model_dump(exclude_unset=True))}).")
    return trigger


def remove_led_trigger(db: Session, viewer: Viewer, trigger_id: str) -> None:
    lead = _lead_who_can(db, viewer, "triggers")
    trigger, assistant = _led_trigger(db, lead, trigger_id)
    triggers.remove_trigger(db, trigger)
    _note(db, viewer, f"Removed @{assistant.name}'s {trigger.kind} trigger.")


def start_led_run(db: Session, viewer: Viewer, name: str, task: str) -> Run:
    """A run for an assistant it leads, on the launcher, with this task."""
    lead = _lead_who_can(db, viewer, "runs")
    assistant = lead_rules.find_led(db, lead, name)
    if not fly_machines.is_configured() or not settings.public_api_url:
        raise LeadNotAllowedError("The studio's launcher isn't set up, so it can't start runs")
    if not assistant.active:
        raise LeadNotAllowedError(f"@{name} is paused: resume it first")
    lead_run = runs_service.get_run(db, viewer.run_id)
    depth = (lead_run.depth if lead_run else 0) + 1
    if depth > settings.trigger_depth_max:
        raise LeadNotAllowedError(f"Hand-offs stop at {settings.trigger_depth_max} deep; this run would be {depth}")
    boards = [slug for slug in service.assistant_boards(db, assistant) if slug in _leads(db, viewer, lead)]
    if not boards:
        raise LeadNotAllowedError(f"@{name} isn't on any board you lead")
    with runs_service.RUN_STARTS:
        if runs_service.has_live_run_started_by(db, assistant, STARTED_BY_LEAD):
            raise LeadNotAllowedError(f"@{name} already has a live run you started; wait for it to finish")
        a_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
        if runs_service.count_runs_started_since(db, assistant, STARTED_BY_LEAD, a_day_ago) >= settings.trigger_runs_per_day:
            raise LeadNotAllowedError(f"@{name} has had {settings.trigger_runs_per_day} runs from a lead today")
        try:
            run, token = runs_service.issue_run(
                db, assistant, boards, lead_rules.addons_for_led_run(lead, assistant), settings.trigger_run_minutes,
                f"{STARTED_BY_LEAD}{lead.name}",
                f"From your lead, @{lead.name}:\n{task.strip()}", depth,
            )
        except runs_service.RunNotAllowedError as error:
            raise LeadNotAllowedError(str(error)) from error
    launcher.launch_run(run.id, token, settings.public_api_url.rstrip("/"))
    _note(db, viewer, f"Started a run for @{name} ({run.id}) on {', '.join(boards)}: {task.strip()}")
    return run


def _lead_who_can(db: Session, viewer: Viewer, *capabilities: str) -> Assistant:
    lead = find_lead(db, viewer)
    for capability in capabilities:
        lead_rules.check_capability(lead, capability)
    return lead


def _leads(db: Session, viewer: Viewer, lead: Assistant) -> list[str]:
    """The boards the lead leads now, on this run."""
    run_boards = None if (viewer.scopes is None or "board:*" in viewer.scopes) else [
        scope.removeprefix("board:") for scope in viewer.scopes if scope.startswith("board:")
    ]
    return lead_rules.boards_it_leads(lead, service.assistant_boards(db, lead), run_boards)


def _trigger_boards(db: Session, viewer: Viewer, lead: Assistant, assistant: Assistant, asked: list[str]) -> list[str]:
    """A lead's trigger works only on boards it leads (all it shares with the assistant, when none are named)."""
    shared = [slug for slug in service.assistant_boards(db, assistant) if slug in _leads(db, viewer, lead)]
    outside = [slug for slug in asked if slug not in shared]
    if outside:
        raise LeadNotAllowedError(f"A trigger you set can only be on boards you lead that @{assistant.name} is on, not: {', '.join(outside)}")
    if not (asked or shared):
        raise LeadNotAllowedError(f"@{assistant.name} isn't on any board you lead")
    return asked or shared


def _led_trigger(db: Session, lead: Assistant, trigger_id: str) -> tuple[AssistantTrigger, Assistant]:
    trigger = db.get(AssistantTrigger, trigger_id)
    if trigger is None:
        raise LeadNotAllowedError(f"No trigger {trigger_id}")
    return trigger, lead_rules.find_led(db, lead, trigger.assistant)


def _describe_led(db: Session, assistant: Assistant) -> LeadAssistant:
    db.refresh(assistant)
    doing = [run.status or "starting" for run in runs_service.list_live_runs(db, assistant.name)]
    return LeadAssistant(
        **service.describe_assistant(db, assistant, for_owner=True).model_dump(),
        triggers=[triggers.describe_trigger(one) for one in triggers.list_triggers(db, assistant.name)],
        doing_now=doing,
    )


def _note(db: Session, viewer: Viewer, text: str) -> None:
    run_notes.note_change(db, viewer.run_id, viewer.assistant_name, text)
