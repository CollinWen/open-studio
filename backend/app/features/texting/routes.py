"""
Texting routes: the settings page's phone link (see it, link a number, confirm
the code texted to it, unlink it), all owner-only, and the webhook Linq posts
each message to, which proves itself with its signature instead of a token.

  GET    /api/texting/link            the link as it stands
  POST   /api/texting/link            {phone}: text it a code
  POST   /api/texting/link/confirm    {code}: link it
  DELETE /api/texting/link            cancel a waiting code, or unlink (forgetting the conversation)
  POST   /api/texting/webhook         from Linq only
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session

from app.auth.owner_auth import require_owner
from app.database import get_db
from app.features.texting import phone_linking, service
from app.features.texting.schemas import PhoneLinkConfirm, PhoneLinkOut, PhoneLinkStart
from app.integrations import linq_client

router = APIRouter(prefix="/texting", tags=["texting"])


@router.get("/link", response_model=PhoneLinkOut, dependencies=[Depends(require_owner)])
def get_link(db: Session = Depends(get_db)):
    return phone_linking.describe_link(db)


@router.post("/link", response_model=PhoneLinkOut, dependencies=[Depends(require_owner)])
def start_link(data: PhoneLinkStart, db: Session = Depends(get_db)):
    try:
        return phone_linking.start_link(db, data.phone)
    except phone_linking.BadPhoneNumberError as error:
        raise HTTPException(status_code=422, detail=str(error))
    except phone_linking.TextingOffError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except linq_client.LinqError as error:
        raise HTTPException(status_code=502, detail=str(error))


@router.post("/link/confirm", response_model=PhoneLinkOut, dependencies=[Depends(require_owner)])
def confirm_link(data: PhoneLinkConfirm, db: Session = Depends(get_db)):
    try:
        return phone_linking.confirm_link(db, data.code)
    except phone_linking.WrongCodeError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.delete("/link", response_model=PhoneLinkOut, dependencies=[Depends(require_owner)])
def unlink(db: Session = Depends(get_db)):
    return phone_linking.unlink(db)


@router.post("/webhook")
async def receive_webhook(request: Request, db: Session = Depends(get_db)) -> dict[str, str]:
    # The raw body, exactly as sent: the signature is over these bytes. Linq sends UTF-8 JSON, so
    # anything else isn't from Linq.
    try:
        body = (await request.body()).decode("utf-8")
        done = service.receive_webhook(db, body, request.headers)
    except (UnicodeDecodeError, linq_client.WebhookNotGenuineError):
        raise HTTPException(status_code=401, detail="Not a genuine Linq webhook")
    return {"done": done}
