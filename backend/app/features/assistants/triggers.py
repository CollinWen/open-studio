"""
Assistant triggers: the owner's list, per assistant, of what starts a run for it on
its own, and how it should respond when one does. A trigger is one of:

  mention   a comment addressed to the assistant (@name, or a reply to it)
  entry     a new entry on one of its boards (only with some tags, if given)
  schedule  some days of the week at a time (UTC)

each narrowed to some of its boards and (for a mention or an entry) to who
wrote it, with the owner's instructions for that case. Firing them is
runs/trigger_firing.py. Used by assistants/routes.py and that file.
"""

from datetime import datetime

from sqlmodel import Session, select

from app.features.assistants.models import AssistantTrigger
from app.features.assistants.schemas import TriggerCreate, TriggerOut, TriggerUpdate


class TriggerNotAllowedError(Exception):
    """The trigger is missing something it needs; the message says what."""


def list_triggers(db: Session, assistant: str | None = None, kind: str | None = None) -> list[AssistantTrigger]:
    """Oldest first, so the list reads in the order the owner made it."""
    query = select(AssistantTrigger).order_by(AssistantTrigger.created_at)
    if assistant:
        query = query.where(AssistantTrigger.assistant == assistant)
    if kind:
        query = query.where(AssistantTrigger.kind == kind)
    return list(db.exec(query))


def get_trigger(db: Session, assistant: str, trigger_id: str) -> AssistantTrigger | None:
    trigger = db.get(AssistantTrigger, trigger_id)
    return trigger if trigger is not None and trigger.assistant == assistant else None


def add_trigger(db: Session, assistant: str, data: TriggerCreate) -> AssistantTrigger:
    trigger = AssistantTrigger(assistant=assistant, **_cleaned(data.model_dump()))
    _check(trigger)
    db.add(trigger)
    db.commit()
    db.refresh(trigger)
    return trigger


def update_trigger(db: Session, trigger: AssistantTrigger, changes: TriggerUpdate) -> AssistantTrigger:
    for field, value in _cleaned(changes.model_dump(exclude_unset=True)).items():
        setattr(trigger, field, value)
    _check(trigger)
    db.add(trigger)
    db.commit()
    db.refresh(trigger)
    return trigger


def note_fired(db: Session, trigger: AssistantTrigger, moment: datetime) -> None:
    trigger.last_fired_at = moment
    db.add(trigger)
    db.commit()


def remove_trigger(db: Session, trigger: AssistantTrigger) -> None:
    db.delete(trigger)
    db.commit()


def remove_assistant_triggers(db: Session, assistant: str) -> None:
    for trigger in list_triggers(db, assistant):
        db.delete(trigger)
    db.commit()


def forget_board(db: Session, slug: str) -> None:
    """A board was deleted: take it out of every trigger narrowed to it. One narrowed to that board
    alone is turned off, so it doesn't widen to all its assistant's boards. Not committed."""
    for trigger in list_triggers(db):
        if slug not in trigger.boards:
            continue
        trigger.boards = [one for one in trigger.boards if one != slug]
        if not trigger.boards:
            trigger.active = False
        db.add(trigger)


def describe_trigger(trigger: AssistantTrigger) -> TriggerOut:
    return TriggerOut(**trigger.model_dump())


def _cleaned(fields: dict) -> dict:
    for name in ("boards", "from_authors", "tags"):
        if fields.get(name) is not None:
            fields[name] = list(dict.fromkeys(value.strip().lower() for value in fields[name] if value.strip()))
    if fields.get("days") is not None:
        fields["days"] = sorted(set(fields["days"]))
    if fields.get("instructions") is not None:
        fields["instructions"] = fields["instructions"].strip()
    return fields


def _check(trigger: AssistantTrigger) -> None:
    if trigger.kind == "schedule" and (not trigger.days or not trigger.time):
        raise TriggerNotAllowedError("A schedule needs at least one day and a time")
