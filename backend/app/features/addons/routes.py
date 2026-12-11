"""
Add-on endpoints:

  GET    /api/addons                    every add-on: kind, service, account, guide (owner only)
  POST   /api/addons                    define one; its guide starts from a template (owner only)
  PATCH  /api/addons/{name}             change its guide (owner only)
  DELETE /api/addons/{name}             remove one; the built-in ones stay (owner only)
  GET    /api/addons/{name}/catalog?q=  an add-on's actions to pick from: the studio's own, or a Composio
                                        toolkit's, each with a hint of what it does (owner only)
  POST   /api/addons/{name}/connect     a Connect Link: Composio's sign-in page for it (owner only)
  POST   /api/addons/{name}/connection  keep the account it came back with, once Composio confirms it
                                        (owner only)

  GET    /api/addon-calls?run=&addon=&state=&limit=  the record of add-on calls, newest first (owner only)
  POST   /api/addon-calls/{id}/answer   approve (run it now) or decline a waiting call (owner only)

  GET    /api/addon-tools?q=            the actions the caller's run may call: picked on or ask (a run token)
  POST   /api/addon-tools/{tool}        call one, body {"arguments": {...}}: run, held or refused (a run token)
  GET    /api/addon-tools/calls/{id}    one of the run's own calls, to see how a waiting one went (a run token)

Which assistants use an add-on, and the owner's instructions for each, are on
the assistant (assistants/routes.py). Assistants with MCP use list_addon_tools and
call_addon_tool instead (assistant_server/addon_tools.py).
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.auth.owner_auth import require_owner
from app.auth.viewer import Viewer, current_viewer
from app.database import get_db
from app.features.addons import call_record, connections, relay, service
from app.features.addons.models import Addon
from app.features.addons.schemas import (
    AddonCall,
    AddonCallAnswer,
    AddonCallOut,
    AddonCallResult,
    AddonCreate,
    AddonOut,
    AddonTool,
    AddonUpdate,
    CatalogTool,
    ConnectionSave,
    ConnectLink,
    ConnectRequest,
)

router = APIRouter(prefix="/addons", tags=["addons"], dependencies=[Depends(require_owner)])
tools_router = APIRouter(prefix="/addon-tools", tags=["addons"])
calls_router = APIRouter(prefix="/addon-calls", tags=["addons"], dependencies=[Depends(require_owner)])


def _found(name: str, db: Session) -> Addon:
    addon = service.get_addon(db, name)
    if addon is None:
        raise HTTPException(status_code=404, detail="Add-on not found")
    return addon


@router.get("", response_model=list[AddonOut])
def list_addons(db: Session = Depends(get_db)):
    return [service.describe_addon(addon) for addon in service.list_addons(db)]


@router.post("", response_model=AddonOut)
def create_addon(data: AddonCreate, db: Session = Depends(get_db)):
    try:
        return service.describe_addon(service.create_addon(db, data))
    except service.AddonExistsError as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.patch("/{name}", response_model=AddonOut)
def update_addon(name: str, changes: AddonUpdate, db: Session = Depends(get_db)):
    return service.describe_addon(service.update_guide(db, _found(name, db), changes.guide))


@router.delete("/{name}", status_code=204)
def remove_addon(name: str, db: Session = Depends(get_db)):
    try:
        service.remove_addon(db, _found(name, db))
    except service.AddonNotAllowedError as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.get("/{name}/catalog", response_model=list[CatalogTool])
def list_catalog(name: str, q: str = "", db: Session = Depends(get_db)):
    try:
        return service.list_catalog(_found(name, db), q)
    except service.AddonNotAllowedError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except service.CatalogUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))


@router.post("/{name}/connect", response_model=ConnectLink)
def start_connection(name: str, data: ConnectRequest, db: Session = Depends(get_db)):
    try:
        return ConnectLink(url=connections.start_connection(_found(name, db), data.return_url))
    except connections.ConnectionNotAllowedError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except connections.ConnectionUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))


@router.post("/{name}/connection", response_model=AddonOut)
def save_connection(name: str, data: ConnectionSave, db: Session = Depends(get_db)):
    try:
        addon = connections.save_connection(db, _found(name, db), data.connected_account_id)
    except connections.ConnectionNotAllowedError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except connections.ConnectionUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))
    return service.describe_addon(addon)


@calls_router.get("", response_model=list[AddonCallOut])
def list_calls(run: str = "", addon: str = "", state: str = "", limit: int = 200, db: Session = Depends(get_db)):
    return [call_record.describe_call(call) for call in call_record.list_calls(db, run, addon, state, limit)]


@calls_router.post("/{call_id}/answer", response_model=AddonCallOut)
def answer_call(call_id: str, answer: AddonCallAnswer, db: Session = Depends(get_db)):
    call = call_record.get_call(db, call_id)
    if call is None:
        raise HTTPException(status_code=404, detail="Call not found")
    try:
        return call_record.describe_call(relay.answer_call(db, call, answer.approve, answer.reason))
    except relay.AnswerNotAllowedError as error:
        raise HTTPException(status_code=409, detail=str(error))


@tools_router.get("/calls/{call_id}", response_model=AddonCallOut)
def get_run_call(call_id: str, viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    try:
        return call_record.describe_call(relay.get_run_call(db, viewer, call_id))
    except relay.AddonRefusedError as error:
        raise HTTPException(status_code=404, detail=str(error))


@tools_router.get("", response_model=list[AddonTool])
def list_run_tools(q: str = "", viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    try:
        return relay.list_run_tools(db, viewer, q)
    except relay.AddonRefusedError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except relay.AddonUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))


@tools_router.post("/{tool}", response_model=AddonCallResult)
def call_run_tool(tool: str, call: AddonCall, viewer: Viewer = Depends(current_viewer), db: Session = Depends(get_db)):
    try:
        return relay.call_run_tool(db, viewer, tool, call.arguments)
    except relay.AddonRefusedError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except relay.AddonUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error))
