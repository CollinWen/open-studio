"""
Run endpoints:

  POST /api/runs               issue a token for an assistant, which starts a run (one
                               session), with an optional task; its kit (with the
                               token) comes back once; with "launch", its sandbox
                               is started on Fly too (owner only)
  GET  /api/runs?assistant=&before=  runs, newest first, a page at a time (owner only)
  GET  /api/runs/notes?run=&assistant=&board=&before=
                               runs' plans, newest first (the owner and assistants)
  GET  /api/runs/{id}          one run: its boards, add-ons, state, scopes, what it added
                               (the owner, or the run's assistant)
  GET  /api/runs/current/sandbox?harness=pi|claude_code
                               what a fresh sandbox needs to start the run of the
                               token it presents: the files for the run's folder
                               (prompt, AGENTS.md, skills, studio connection), the
                               studio's addresses, and the start command (a run's
                               own token, while it's live)
  GET  /api/runs/current/sandbox.sh?harness=pi|claude_code
                               the same, as the shell script the kit's line runs;
                               a refusal is a script too, which says why
  GET  /api/runs/{id}/sandbox[.sh]?harness=...
                               the same for a named run (the owner, or the run's assistant)
  POST /api/runs/plans         write a plan {text, board} on the run of the token
                               presented (assistants on a run)
  POST /api/runs/{id}/status   the run's one line on what it's doing now {text}
                               (the owner, or the run's assistant, while it's live)
  POST /api/runs/{id}/session  note where the harness keeps its session (a link the
                               owner can follow to watch the assistant work)
                               (the owner, or the run's assistant, while it's live; only
                               to a site in SESSION_LINK_SITES)
  POST /api/runs/{id}/finish   end it with a summary; its token stops working
                               (the owner, or the run's assistant)
  POST /api/runs/{id}/log      what its sandbox printed since last time, added to its log
                               (the run's assistant, while it's live)
  GET  /api/runs/{id}/log      its log, the newest part (owner only; run_log.py)
  DELETE /api/runs/{id}?with_what_it_added=false
                               delete it and its record, finishing it first if it's live;
                               what it added stays unless asked (owner only; run_removal.py)

Assistants on a run read it, write plans, leave their session link and finish it with the
get_my_run, log_plan, set_run_session and finish_run tools
(assistant_server/run_tools.py).
"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from sqlmodel import Session

from app.auth.owner_auth import require_owner
from app.auth.viewer import Viewer, current_viewer
from app.database import get_db
from app.features.runs import run_log, run_notes, run_removal, service
from app.features.runs.models import Run
from app.features.runs.sandbox_script import write_refusal_script, write_sandbox_script
from app.features.runs.schemas import HarnessName, RunCreate, RunFinish, RunKit, RunLogLines, RunLogOut, RunOut, PlanCreate, RunNoteOut, RunSession, RunStatus, SandboxSetup
from app.features.skills.service import SkillsUnavailableError, UnknownSkillsError

router = APIRouter(prefix="/runs", tags=["runs"])


def _visible(run_id: str, viewer: Viewer, db: Session) -> Run:
    run = service.get_run(db, run_id)
    if run is None or not service.can_see_run(viewer, run):
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.post("", response_model=RunKit, dependencies=[Depends(require_owner)])
def start_run(data: RunCreate, request: Request, viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    try:
        run, token = service.start_run(db, data, viewer, str(request.base_url))
    except service.RunNotAllowedError as error:
        raise HTTPException(status_code=403, detail=str(error))
    return service.make_kit(db, run, token, str(request.base_url))


@router.get("", response_model=list[RunOut], dependencies=[Depends(require_owner)])
def list_runs(assistant: str | None = None, before: datetime | None = None, db: Session = Depends(get_db)):
    return service.list_runs(db, assistant, before)


@router.get("/notes", response_model=list[RunNoteOut])
def list_notes(
    run: str | None = None,
    assistant: str | None = None,
    board: str | None = None,
    before: datetime | None = None,
    viewer: Viewer = Depends(current_viewer),
    db: Session = Depends(get_db),
):
    try:
        return run_notes.list_notes(db, viewer, run_id=run, assistant=assistant, board=board, before=before)
    except run_notes.NoteNotAllowedError as error:
        raise HTTPException(status_code=401, detail=str(error))


@router.post("/plans", response_model=RunNoteOut)
def add_plan(data: PlanCreate, viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    try:
        return run_notes.add_plan(db, viewer, data)
    except run_notes.NoteNotAllowedError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except run_notes.NoteLimitError as error:
        raise HTTPException(status_code=429, detail=str(error))


@router.get("/{run_id}", response_model=RunOut)
def get_run(run_id: str, viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    return service.describe_run(db, _visible(run_id, viewer, db))


@router.get("/current/sandbox", response_model=SandboxSetup)
def get_current_sandbox_setup(
    request: Request,
    harness: HarnessName = "pi",
    viewer: Viewer = Depends(current_viewer),
    db: Session = Depends(get_db),
):
    """The sandbox setup for the run whose token is presented: all a sandbox needs is its token."""
    return get_sandbox_setup(_current_run_id(viewer), request, harness, viewer, db)


@router.get("/current/sandbox.sh", response_class=PlainTextResponse)
def get_current_sandbox_script(
    request: Request,
    harness: HarnessName = "pi",
    viewer: Viewer = Depends(current_viewer),
    db: Session = Depends(get_db),
):
    try:
        run_id = _current_run_id(viewer)
    except HTTPException as error:
        return PlainTextResponse(write_refusal_script(str(error.detail)), status_code=error.status_code)
    return get_sandbox_script(run_id, request, harness, viewer, db)


def _current_run_id(viewer: Viewer) -> str:
    """The run of the token presented; the owner has none (they name a run instead)."""
    if viewer.is_owner:
        raise HTTPException(status_code=400, detail="The owner has no current run: use /api/runs/{id}/sandbox")
    return viewer.run_id


@router.get("/{run_id}/sandbox", response_model=SandboxSetup)
def get_sandbox_setup(
    run_id: str,
    request: Request,
    harness: HarnessName = "pi",
    viewer: Viewer = Depends(current_viewer),
    db: Session = Depends(get_db),
):
    if viewer.role == "visitor":
        raise HTTPException(
            status_code=401,
            detail="No live run token: set OPEN_STUDIO_TOKEN to the token from the run's kit "
            "(a token stops working when its run finishes or runs out, or its assistant is paused)",
        )
    run = _visible(run_id, viewer, db)
    try:
        return service.make_sandbox_setup(db, run, harness, str(request.base_url))
    except service.RunNotAllowedError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except UnknownSkillsError as error:
        raise HTTPException(status_code=409, detail=f"{error}. Check ASSISTANT_RESOURCES or the assistant's skills")
    except SkillsUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))


@router.get("/{run_id}/sandbox.sh", response_class=PlainTextResponse)
def get_sandbox_script(
    run_id: str,
    request: Request,
    harness: HarnessName = "pi",
    viewer: Viewer = Depends(current_viewer),
    db: Session = Depends(get_db),
):
    try:
        setup = get_sandbox_setup(run_id, request, harness, viewer, db)
    except HTTPException as error:
        return PlainTextResponse(write_refusal_script(str(error.detail)), status_code=error.status_code)
    return PlainTextResponse(write_sandbox_script(setup), media_type="text/x-shellscript")


@router.post("/{run_id}/session", response_model=RunOut)
def set_run_session(run_id: str, data: RunSession, viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    try:
        run = service.set_run_session(db, _visible(run_id, viewer, db), data.url)
    except service.SessionSiteNotAllowedError as error:
        raise HTTPException(status_code=422, detail=str(error))
    except service.RunNotAllowedError as error:
        raise HTTPException(status_code=409, detail=str(error))
    return service.describe_run(db, run)


@router.post("/{run_id}/status", response_model=RunOut)
def set_run_status(run_id: str, data: RunStatus, viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    run = _visible(run_id, viewer, db)
    if not service.is_live(run):
        raise HTTPException(status_code=409, detail="This run is over")
    return service.describe_run(db, service.set_run_status(db, run, data.text))


@router.post("/{run_id}/log", status_code=204)
def add_to_run_log(run_id: str, data: RunLogLines, viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    run = _visible(run_id, viewer, db)
    if not service.is_live(run):
        raise HTTPException(status_code=409, detail="This run is over")
    run_log.append_to_log(db, run.id, data.text)


@router.get("/{run_id}/log", response_model=RunLogOut, dependencies=[Depends(require_owner)])
def get_run_log(run_id: str, db: Session = Depends(get_db)):
    if service.get_run(db, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run_log.read_log(db, run_id).model_dump()


@router.post("/{run_id}/finish", response_model=RunOut)
def finish_run(run_id: str, data: RunFinish, viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    run = service.finish_run(db, _visible(run_id, viewer, db), data.summary)
    return service.describe_run(db, run)


@router.delete("/{run_id}", status_code=204, dependencies=[Depends(require_owner)])
def delete_run(run_id: str, with_what_it_added: bool = False, db: Session = Depends(get_db)):
    run = service.get_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    run_removal.delete_run(db, run, with_what_it_added)
