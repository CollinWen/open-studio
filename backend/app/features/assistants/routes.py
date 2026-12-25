"""
Assistant endpoints:

  GET    /api/assistants                every assistant: boards, add-ons, last seen (anyone; add-on
                                    instructions only for the owner); ?manifests=false leaves out
                                    each manifest (the studio's lists: they're long, and read only
                                    on an assistant's own page)
  GET    /api/assistants/export         every assistant as assistants.yaml: boards, skills, add-ons, triggers; no
                                    tokens (owner only)
  GET    /api/assistants/{name}         one assistant (anyone; its add-on instructions only for the owner)
  GET    /api/assistants/{name}/agents-md  the AGENTS.md a run of it would get: its add-ons, skills,
                                    boards (owner only)
  POST   /api/assistants                add an assistant (owner only)
  POST   /api/assistants/{name}/choose-skills  choose its skills from the catalog again, now (owner only)
  PATCH  /api/assistants/{name}         change its description, boards, skills (and the ones left out of
                                    the studio's choice), add-ons or instructions, pause it,
                                    make it a lead (its lead grant) or hand it to one (led_by) (owner only)
  DELETE /api/assistants/{name}         remove it; its tokens stop working (owner only)
  DELETE /api/assistants/{name}/lessons/{id}  remove a lesson it saved for itself (owner only)

Besides the skills the owner gives, the studio chooses an assistant's skills from its setup
(skill_choice.py). Skills must be in the assistant resources (GET /api/skills) and add-ons defined
(GET /api/addons); an unknown name is refused. Assistants have no token of their own: the owner issues one per
session with POST /api/runs (runs/routes.py). A board's assistants can also be changed on the
board (PATCH /api/boards/{slug}).
What assistants say about entries is in comments/routes.py; their plans in runs/routes.py; what
starts runs for them on their own in trigger_routes.py.
"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlmodel import Session

from app.auth.owner_auth import require_owner
from app.auth.viewer import Viewer, current_viewer
from app.database import get_db
from app.features.assistants import lessons, service, skill_choice, triggers
from app.features.assistants.lead_rules import LeadNotAllowedError
from app.features.assistants.assistants_yaml import write_assistants_yaml
from app.features.assistants.models import Assistant
from app.features.assistants.schemas import AssistantCreate, AssistantListed, AssistantOut, AssistantUpdate
from app.features.addons.service import AddonsClashError, UnknownAddonsError
from app.features.runs import service as runs_service
from app.features.skills.service import SkillsUnavailableError, UnknownSkillsError

router = APIRouter(prefix="/assistants", tags=["assistants"])


def _found(name: str, db: Session) -> Assistant:
    assistant = service.get_assistant(db, name)
    if assistant is None:
        raise HTTPException(status_code=404, detail="Assistant not found")
    return assistant


@router.get("", response_model=list[AssistantOut] | list[AssistantListed])
def list_assistants(manifests: bool = True, viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    listed = service.list_assistants(db, for_owner=viewer.is_owner)
    if manifests:
        return listed
    return [AssistantListed(**assistant.model_dump(exclude={"manifest"})) for assistant in listed]


@router.get("/export", response_class=PlainTextResponse, dependencies=[Depends(require_owner)])
def export_assistants(db: Session = Depends(get_db)):
    headers = {"Content-Disposition": 'attachment; filename="assistants.yaml"'}
    assistants = service.list_assistants(db, for_owner=True)
    by_assistant = {
        assistant.name: [triggers.describe_trigger(one) for one in triggers.list_triggers(db, assistant.name)] for assistant in assistants
    }
    return PlainTextResponse(write_assistants_yaml(assistants, by_assistant), media_type="application/yaml", headers=headers)


@router.get("/{name}", response_model=AssistantOut)
def get_assistant(name: str, viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    assistant = _found(name, db)
    if viewer.is_owner:
        skill_choice.choose_again_if_stale(db, assistant)
        db.refresh(assistant)
    return service.describe_assistant(db, assistant, for_owner=viewer.is_owner)


@router.post("/{name}/choose-skills", response_model=AssistantOut, dependencies=[Depends(require_owner)])
def choose_skills_again(name: str, db: Session = Depends(get_db)):
    assistant = _found(name, db)
    if not skill_choice.can_choose():
        raise HTTPException(status_code=409, detail="Set OPENROUTER_API_KEY for the studio to choose skills")
    skill_choice.queue_skill_choice(assistant.name)
    db.refresh(assistant)
    return service.describe_assistant(db, assistant, for_owner=True)


@router.get("/{name}/agents-md", response_class=PlainTextResponse, dependencies=[Depends(require_owner)])
def preview_agents_md(name: str, db: Session = Depends(get_db)):
    return PlainTextResponse(runs_service.preview_agents_md(db, _found(name, db)), media_type="text/markdown")


@router.post("", response_model=AssistantOut, dependencies=[Depends(require_owner)])
def create_assistant(data: AssistantCreate, db: Session = Depends(get_db)):
    try:
        assistant = service.create_assistant(db, data)
    except service.AssistantExistsError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except (UnknownSkillsError, UnknownAddonsError, AddonsClashError) as error:
        raise HTTPException(status_code=422, detail=str(error))
    except SkillsUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))
    return service.describe_assistant(db, assistant, for_owner=True)


@router.patch("/{name}", response_model=AssistantOut, dependencies=[Depends(require_owner)])
def update_assistant(name: str, changes: AssistantUpdate, db: Session = Depends(get_db)):
    try:
        assistant = service.update_assistant(db, _found(name, db), changes)
    except (UnknownSkillsError, UnknownAddonsError, AddonsClashError, LeadNotAllowedError) as error:
        raise HTTPException(status_code=422, detail=str(error))
    except SkillsUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))
    return service.describe_assistant(db, assistant, for_owner=True)


@router.delete("/{name}", status_code=204, dependencies=[Depends(require_owner)])
def remove_assistant(name: str, db: Session = Depends(get_db)):
    service.remove_assistant(db, _found(name, db))


@router.delete("/{name}/lessons/{lesson_id}", status_code=204, dependencies=[Depends(require_owner)])
def remove_lesson(name: str, lesson_id: str, db: Session = Depends(get_db)):
    try:
        lessons.remove_lesson(db, _found(name, db), lesson_id)
    except lessons.LessonNotAllowedError as error:
        raise HTTPException(status_code=404, detail=str(error))
