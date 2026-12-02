"""
Agent trigger endpoints (owner only): what starts a run for an agent on its
own, and how it should respond (agents/triggers.py).

  GET    /api/agents/{name}/triggers        its triggers, oldest first
  POST   /api/agents/{name}/triggers        add one {kind, boards, from_authors, tags,
                                            days, time, instructions, active}
  PATCH  /api/agents/{name}/triggers/{id}   change one (its kind stays)
  DELETE /api/agents/{name}/triggers/{id}   remove one
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.auth.owner_auth import require_owner
from app.database import get_db
from app.features.agents import service, triggers
from app.features.agents.models import AgentTrigger
from app.features.agents.schemas import TriggerCreate, TriggerOut, TriggerUpdate

router = APIRouter(prefix="/agents/{name}/triggers", tags=["agents"], dependencies=[Depends(require_owner)])


def _agent_name(name: str, db: Session) -> str:
    if service.get_agent(db, name) is None:
        raise HTTPException(status_code=404, detail="Agent not found")
    return name


def _found(name: str, trigger_id: str, db: Session) -> AgentTrigger:
    trigger = triggers.get_trigger(db, _agent_name(name, db), trigger_id)
    if trigger is None:
        raise HTTPException(status_code=404, detail="Trigger not found")
    return trigger


@router.get("", response_model=list[TriggerOut])
def list_triggers(name: str, db: Session = Depends(get_db)):
    return [triggers.describe_trigger(one) for one in triggers.list_triggers(db, _agent_name(name, db))]


@router.post("", response_model=TriggerOut)
def add_trigger(name: str, data: TriggerCreate, db: Session = Depends(get_db)):
    try:
        return triggers.describe_trigger(triggers.add_trigger(db, _agent_name(name, db), data))
    except triggers.TriggerNotAllowedError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.patch("/{trigger_id}", response_model=TriggerOut)
def update_trigger(name: str, trigger_id: str, changes: TriggerUpdate, db: Session = Depends(get_db)):
    try:
        return triggers.describe_trigger(triggers.update_trigger(db, _found(name, trigger_id, db), changes))
    except triggers.TriggerNotAllowedError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.delete("/{trigger_id}", status_code=204)
def remove_trigger(name: str, trigger_id: str, db: Session = Depends(get_db)):
    triggers.remove_trigger(db, _found(name, trigger_id, db))
