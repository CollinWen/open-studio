"""
Trigger firing: the studio starting a run for an assistant on its own when one of
its triggers (assistants/triggers.py) matches what just happened: a comment
addressed to it, a new entry on its boards, or a schedule coming due. The
run's task says what happened, then how the owner wants it to respond (the
trigger's instructions), and its prompt adds the entry and its comments
(task_context.py); it is short (TRIGGER_RUN_MINUTES) and its sandbox is
started on the launcher.

The guards, so assistants can't keep starting each other:
  - never for a paused assistant, nor for what an assistant did itself
  - an assistant's reply starts nothing (it waits in the inbox it reaches): only a new
    comment hands work over. The owner's replies do start runs.
  - at most TRIGGER_RUNS_PER_DAY triggered runs per assistant a day, and one live at a
    time (a mention while one is live waits in its inbox for the next run)
  - each triggered run is one hand-off deeper than the run whose comment or entry
    started it (the owner's at 0); none past TRIGGER_DEPTH_MAX
  - not when one of its add-ons can't work in the sandbox's harness: the run is kept, ended,
    with the reason on it, so the owner sees what to fix
  - only when the launcher is set up and PUBLIC_API_URL says where the studio is

Called by comments/service.py, entries/service.py and run_clock.py (schedules);
it never stops them from saving. would_start_for_comment and would_start_for_entry
answer, without starting anything, whose run something would start (texting
holds such an action for the owner's OK first).
"""

import logging
from datetime import datetime, timedelta, timezone

from sqlmodel import Session

from app.config import settings
from app.features.assistants import service as assistants_service
from app.features.assistants import triggers as triggers_service
from app.features.assistants.models import Assistant, AssistantTrigger
from app.features.comments.mentions import OWNER
from app.features.runs import launcher, service as runs_service
from app.features.runs.schemas import ALL_BOARDS
from app.integrations import fly_machines

log = logging.getLogger(__name__)

TRIGGERED = "trigger:"


def fire_for_comment(
    db: Session,
    mentions: list[str],
    writer: str,
    writer_run_id: str | None,
    comment_id: str,
    entry_id: str,
    entry_title: str,
    board: str,
    text: str,
    is_reply: bool = False,
    answered: str = "",
) -> list[str]:
    """Start a run for each assistant the comment addresses that has a matching mention trigger.
    `answered` is the text of the comment it replies to."""
    if is_reply and writer != OWNER:
        return []
    happened = (
        f'@{writer} wrote to you on "{entry_title}" (entry {entry_id}, on {board}), comment {comment_id}:\n'
        f'"{text}"\n'
        + (f'It answers this comment:\n"{answered}"\n' if answered else "")
        + "Look at your inbox too (read_comments mentioning you). If it asks "
        f'you for something, do it and answer with comment_on_entry(entry_id="{entry_id}", reply_to="{comment_id}"). '
        "If you turn it down, say why once. If it asks for nothing, write nothing and finish the run."
    )
    return _fire(db, "mention", [name for name in mentions if name != writer], writer, writer_run_id, board, happened, entry_id)


def fire_for_entry(
    db: Session, board: str, entry_id: str, title: str, tags: list[str], added_by: str, run_id: str | None
) -> list[str]:
    """Start a run for each assistant on the entry's board with a matching new-entry trigger."""
    adder = added_by.removeprefix("assistant:")
    happened = (
        f'A new entry on {board}, added by {added_by}: "{title}" (entry {entry_id}). '
        "If it's nothing for you, finish the run straight away."
    )
    names = [assistant.name for assistant in assistants_service.list_assistants(db) if board in assistant.boards]
    return _fire(db, "entry", names, adder, run_id, board, happened, entry_id, tags={tag.lower() for tag in tags})


def would_start_for_comment(db: Session, mentions: list[str], writer: str, board: str) -> list[str]:
    """The assistants a comment addressing these names would start a run for (nothing is started)."""
    return [assistant.name for assistant, _ in _matching(db, "mention", [n for n in mentions if n != writer], writer, board, None)]


def would_start_for_entry(db: Session, board: str, tags: list[str], added_by: str) -> list[str]:
    """The assistants a new entry on this board would start a run for (nothing is started). Tags not yet
    suggested count as matching any tag a trigger asks for, so a run is never started unasked."""
    names = [assistant.name for assistant in assistants_service.list_assistants(db) if board in assistant.boards]
    wanted = {tag.lower() for tag in tags} if tags else None
    return [assistant.name for assistant, _ in _matching(db, "entry", names, added_by.removeprefix("assistant:"), board, wanted)]


def fire_due_schedules(db: Session, now: datetime) -> list[str]:
    """Start a run for each schedule trigger that has come due today and hasn't fired since."""
    started = []
    for trigger in triggers_service.list_triggers(db, kind="schedule"):
        if not trigger.active or not _is_due(trigger, now):
            continue
        assistant = assistants_service.get_assistant(db, trigger.assistant)
        happened = f"Your scheduled run ({_days_and_time(trigger)} UTC)."
        if assistant is not None and _launcher_ready():
            run_id = _start(db, assistant, trigger, trigger.boards or [ALL_BOARDS], happened, depth=1, now=now)
            started += [run_id] if run_id else []
        triggers_service.note_fired(db, trigger, now)
    return started


def _fire(
    db: Session,
    kind: str,
    names: list[str],
    source: str,
    source_run_id: str | None,
    board: str,
    happened: str,
    about_entry_id: str,
    tags: set[str] | None = None,
) -> list[str]:
    if not names or not _launcher_ready():
        return []
    source_run = runs_service.get_run(db, source_run_id) if source_run_id else None
    depth = (source_run.depth if source_run else 0) + 1
    if depth > settings.trigger_depth_max:
        return []
    started = []
    for assistant, trigger in _matching(db, kind, names, source, board, tags):
        run_id = _start(db, assistant, trigger, [board], happened, depth, datetime.now(timezone.utc), about_entry_id)
        started += [run_id] if run_id else []
    return started


def _matching(
    db: Session, kind: str, names: list[str], source: str, board: str, tags: set[str] | None
) -> list[tuple[Assistant, AssistantTrigger]]:
    """Each named assistant (not the source) with a trigger of this kind that matches, and that trigger.
    Nothing matches while the launcher isn't set up, since nothing could start."""
    if not names or not _launcher_ready():
        return []
    found = []
    for name in dict.fromkeys(names):
        assistant = assistants_service.get_assistant(db, name)
        if assistant is None or name == source or not assistant.active:
            continue
        boards = assistants_service.assistant_boards(db, assistant)
        trigger = next(
            (one for one in triggers_service.list_triggers(db, name, kind) if _matches(one, board, boards, source, tags)),
            None,
        )
        if trigger is not None:
            found.append((assistant, trigger))
    return found


def _matches(trigger: AssistantTrigger, board: str, assistant_boards: list[str], source: str, tags: set[str] | None) -> bool:
    if not trigger.active or board not in (trigger.boards or assistant_boards):
        return False
    if trigger.from_authors and source not in trigger.from_authors:
        return False
    return not (tags is not None and trigger.tags and not set(trigger.tags) & tags)


def _start(
    db: Session,
    assistant: Assistant,
    trigger: AssistantTrigger,
    boards: list[str],
    happened: str,
    depth: int,
    now: datetime,
    about_entry_id: str = "",
) -> str | None:
    """A run for the assistant, if its guards allow one now: checked and issued under RUN_STARTS, so two
    triggers at once can't both pass "one live run" or the day's limit."""
    task = happened
    if trigger.instructions:
        task += f"\n\nHow to respond, from the owner:\n{trigger.instructions}"
    with runs_service.RUN_STARTS:
        if not _may_start(db, assistant):
            return None
        try:
            run, token = runs_service.issue_run(
                db, assistant, boards, None, settings.trigger_run_minutes, f"{TRIGGERED}{trigger.kind}", task, depth,
                harness=settings.sandbox_harness, about_entry_id=about_entry_id,
            )
        except runs_service.AddonsCannotWorkError as error:
            _keep_unstarted_run(db, assistant, trigger, boards, task, depth, str(error))
            triggers_service.note_fired(db, trigger, now)
            return None
        except runs_service.RunNotAllowedError as error:
            log.info("Trigger %s didn't start a run for %s: %s", trigger.id, assistant.name, error)
            return None
    triggers_service.note_fired(db, trigger, now)
    launcher.launch_run(run.id, token, settings.public_api_url.rstrip("/"))
    return run.id


def _keep_unstarted_run(
    db: Session, assistant: Assistant, trigger: AssistantTrigger, boards: list[str], task: str, depth: int, reason: str
) -> None:
    """Nobody is there to read a refusal when a trigger fires, so it's kept as a run that never started."""
    run, _ = runs_service.issue_run(
        db, assistant, boards, None, settings.trigger_run_minutes, f"{TRIGGERED}{trigger.kind}", task, depth
    )
    launcher.note_not_started(run.id, reason)
    db.refresh(run)
    runs_service.finish_run(db, run, "")


def _launcher_ready() -> bool:
    return fly_machines.is_configured() and bool(settings.public_api_url)


def _may_start(db: Session, assistant: Assistant) -> bool:
    if not assistant.active or runs_service.has_live_run_started_by(db, assistant, TRIGGERED):
        return False
    a_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
    return runs_service.count_runs_started_since(db, assistant, TRIGGERED, a_day_ago) < settings.trigger_runs_per_day


def _is_due(trigger: AssistantTrigger, now: datetime) -> bool:
    hours, minutes = (int(part) for part in trigger.time.split(":"))
    due = now.replace(hour=hours, minute=minutes, second=0, microsecond=0)
    if now.weekday() not in trigger.days or now < due:
        return False
    last = trigger.last_fired_at
    if last is not None and last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    return last is None or last < due


DAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def _days_and_time(trigger: AssistantTrigger) -> str:
    return f"{', '.join(DAY_NAMES[day] for day in trigger.days)} at {trigger.time}"
