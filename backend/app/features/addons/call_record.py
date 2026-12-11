"""
Call record: one line for every call a run makes to an add-on action through
the studio's door, whatever came of it (done, failed, refused, waiting on the
owner, declined), with its arguments. The owner reads it on a run's page and
on an add-on's page (every run's calls to it); a run reads its own lines, to
see how a call waiting on the owner went.

Writes and reads only; what decides a call is relay.py. Used by relay.py and
addons/routes.py.
"""

import json
from datetime import datetime, timezone
from typing import Any

from sqlmodel import Session, col, select

from app.config import settings
from app.features.addons.models import AddonCall
from app.features.addons.schemas import AddonCallOut

LIST_LIMIT_MAX = 500


def record_call(
    db: Session, run_id: str, assistant_id: str, assistant: str, addon: str, tool: str,
    arguments: dict[str, Any], state: str, reason: str = "",
) -> AddonCall:
    call = AddonCall(
        run_id=run_id, assistant_id=assistant_id, assistant=assistant, addon=addon, tool=tool,
        arguments=arguments, state=state, reason=reason,
    )
    return _save(db, call)


def set_outcome(db: Session, call: AddonCall, state: str, reason: str = "", result: Any = None) -> AddonCall:
    """A call's outcome once known; `result` is kept (cut to size) for a run to fetch later."""
    call.state, call.reason = state, reason
    if result is not None:
        call.result = _kept(result)
    return _save(db, call)


def mark_answered(call: AddonCall) -> None:
    call.answered_at = datetime.now(timezone.utc)


def get_call(db: Session, call_id: str) -> AddonCall | None:
    return db.get(AddonCall, call_id)


def list_calls(
    db: Session, run_id: str = "", addon: str = "", state: str = "", limit: int = 200
) -> list[AddonCall]:
    """Newest first, narrowed to one run, one add-on or one state when given."""
    query = select(AddonCall)
    if run_id:
        query = query.where(AddonCall.run_id == run_id)
    if addon:
        query = query.where(AddonCall.addon == addon)
    if state:
        query = query.where(AddonCall.state == state)
    query = query.order_by(col(AddonCall.created_at).desc()).limit(min(max(limit, 1), LIST_LIMIT_MAX))
    return list(db.exec(query).all())


def describe_call(call: AddonCall) -> AddonCallOut:
    return AddonCallOut(**call.model_dump())


def _kept(result: Any) -> Any:
    """The result as it is, or its first characters as text when it's too long to keep whole."""
    text = json.dumps(result, default=str)
    limit = settings.addon_call_result_kept_chars
    return result if len(text) <= limit else {"cut_to": limit, "text": text[:limit]}


def _save(db: Session, call: AddonCall) -> AddonCall:
    db.add(call)
    db.commit()
    db.refresh(call)
    return call
