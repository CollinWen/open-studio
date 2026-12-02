"""
Agent triggers: the owner's list, per agent, of what starts a run for it on
its own, and how it should respond when one does. A trigger is one of:

  mention   a comment addressed to the agent (@name, or a reply to it)
  entry     a new entry on one of its boards (only with some tags, if given)
  schedule  some days of the week at a time (UTC)

each narrowed to some of its boards and (for a mention or an entry) to who
wrote it, with the owner's instructions for that case. Firing them is
runs/trigger_firing.py. Used by agents/routes.py and that file.
"""

from datetime import datetime

from sqlmodel import Session, select

from app.features.agents.models import AgentTrigger
from app.features.agents.schemas import TriggerCreate, TriggerOut, TriggerUpdate


class TriggerNotAllowedError(Exception):
    """The trigger is missing something it needs; the message says what."""


def list_triggers(db: Session, agent: str | None = None, kind: str | None = None) -> list[AgentTrigger]:
    """Oldest first, so the list reads in the order the owner made it."""
    query = select(AgentTrigger).order_by(AgentTrigger.created_at)
    if agent:
        query = query.where(AgentTrigger.agent == agent)
    if kind:
        query = query.where(AgentTrigger.kind == kind)
    return list(db.exec(query))


def get_trigger(db: Session, agent: str, trigger_id: str) -> AgentTrigger | None:
    trigger = db.get(AgentTrigger, trigger_id)
    return trigger if trigger is not None and trigger.agent == agent else None


def add_trigger(db: Session, agent: str, data: TriggerCreate) -> AgentTrigger:
    trigger = AgentTrigger(agent=agent, **_cleaned(data.model_dump()))
    _check(trigger)
    db.add(trigger)
    db.commit()
    db.refresh(trigger)
    return trigger


def update_trigger(db: Session, trigger: AgentTrigger, changes: TriggerUpdate) -> AgentTrigger:
    for field, value in _cleaned(changes.model_dump(exclude_unset=True)).items():
        setattr(trigger, field, value)
    _check(trigger)
    db.add(trigger)
    db.commit()
    db.refresh(trigger)
    return trigger


def note_fired(db: Session, trigger: AgentTrigger, moment: datetime) -> None:
    trigger.last_fired_at = moment
    db.add(trigger)
    db.commit()


def remove_trigger(db: Session, trigger: AgentTrigger) -> None:
    db.delete(trigger)
    db.commit()


def remove_agent_triggers(db: Session, agent: str) -> None:
    for trigger in list_triggers(db, agent):
        db.delete(trigger)
    db.commit()


def describe_trigger(trigger: AgentTrigger) -> TriggerOut:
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


def _check(trigger: AgentTrigger) -> None:
    if trigger.kind == "schedule" and (not trigger.days or not trigger.time):
        raise TriggerNotAllowedError("A schedule needs at least one day and a time")
