"""
Phone linking: how the owner links their phone to the studio and unlinks it.

The owner (signed in on the settings page) types their number; the studio
texts it a six-digit code from its own line; the owner types the code back on
the settings page. That proves they hold both the studio and the phone. Only
then do texts from that number reach the studio (service.py). A code works
for CODE_MINUTES and for CODE_TRIES wrong guesses. A phone already linked
stays linked until a new number's code comes back; then the old one, and what
was said with it, is forgotten. Unlinking (or cancelling a waiting code) is
unlink().

Used by texting/routes.py.
"""

import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone

from sqlmodel import Session, delete

from app.config import settings
from app.features.texting.models import OWNER_PHONE, PENDING_PHONE, HeldAction, PhoneLink, TextMessage
from app.features.texting.schemas import PhoneLinkOut
from app.integrations import linq_client

CODE_MINUTES = 10
CODE_TRIES = 5
CODE_TEXT = (
    "Open Studio: your code is {code}. Type it on the studio's settings page to link this phone. "
    "If you didn't ask for it, ignore this text."
)
LINKED_TEXT = "Open Studio: this phone is linked. Text me to add entries, ask about the studio or start a run."


class TextingOffError(Exception):
    """The studio has no Linq line set up."""


class BadPhoneNumberError(Exception):
    """Not a phone number the studio can text."""


class WrongCodeError(Exception):
    """No code waiting, a wrong code, one that ran out, or too many tries."""


def describe_link(db: Session) -> PhoneLinkOut:
    """A waiting code first (it's what the owner is doing now), else the phone in use."""
    link = db.get(PhoneLink, PENDING_PHONE) or linked_phone(db)
    return PhoneLinkOut(
        texting_on=linq_client.is_configured(),
        studio_number=settings.linq_phone_number,
        state=link.state if link else "none",  # type: ignore[arg-type]
        phone=link.phone if link else "",
        linked_at=link.linked_at if link else None,
    )


def start_link(db: Session, phone: str) -> PhoneLinkOut:
    """Text a new code to this number; it's linked once the code comes back (confirm_link)."""
    if not linq_client.is_configured():
        raise TextingOffError(
            "Texting is off: the studio has no Linq line (LINQ_API_KEY, LINQ_PHONE_NUMBER, LINQ_WEBHOOK_SECRET)"
        )
    phone = normalize_phone(phone)
    code = f"{secrets.randbelow(1_000_000):06d}"
    chat_id = linq_client.send_text(phone, CODE_TEXT.format(code=code)).chat_id
    _forget_pending(db)
    db.add(
        PhoneLink(
            id=PENDING_PHONE,
            phone=phone,
            state="waiting",
            code_hash=_hash(code),
            code_sent_at=datetime.now(timezone.utc),
            chat_id=chat_id,
        )
    )
    db.commit()
    return describe_link(db)


def confirm_link(db: Session, code: str) -> PhoneLinkOut:
    link = db.get(PhoneLink, PENDING_PHONE)
    if link is None or not link.code_hash:
        raise WrongCodeError("No code is waiting: link a number first")
    sent_at = link.code_sent_at.replace(tzinfo=link.code_sent_at.tzinfo or timezone.utc) if link.code_sent_at else None
    if sent_at is None or datetime.now(timezone.utc) - sent_at > timedelta(minutes=CODE_MINUTES):
        raise WrongCodeError("That code ran out: link the number again for a new one")
    if link.wrong_codes >= CODE_TRIES:
        raise WrongCodeError("Too many wrong codes: link the number again for a new one")
    if not secrets.compare_digest(_hash(code.strip()), link.code_hash):
        link.wrong_codes += 1
        db.add(link)
        db.commit()
        raise WrongCodeError("That isn't the code")
    in_use = linked_phone(db)
    if in_use is not None and in_use.phone != link.phone:
        _forget_conversation(db)
    if in_use is not None:
        db.delete(in_use)
    db.delete(link)
    db.flush()
    link = PhoneLink(id=OWNER_PHONE, phone=link.phone, state="linked", chat_id=link.chat_id,
                     linked_at=datetime.now(timezone.utc))
    db.add(link)
    db.commit()
    try:
        linq_client.send_text(link.phone, LINKED_TEXT, link.chat_id)
    except linq_client.LinqError:
        pass  # Linked all the same; the welcome is only a courtesy.
    return describe_link(db)


def unlink(db: Session) -> PhoneLinkOut:
    """Cancel a waiting code if there is one (a phone in use stays); otherwise unlink the phone in use,
    forgetting what was said with it."""
    if db.get(PhoneLink, PENDING_PHONE) is not None:
        _forget_pending(db)
    else:
        _forget_conversation(db)
        db.exec(delete(PhoneLink))  # type: ignore[call-overload]
    db.commit()
    return describe_link(db)


def linked_phone(db: Session) -> PhoneLink | None:
    """The owner's phone, only once its code came back."""
    link = db.get(PhoneLink, OWNER_PHONE)
    return link if link is not None and link.state == "linked" else None


def normalize_phone(phone: str) -> str:
    """E.164 ("+15551234567"). A number of ten digits with no country code is taken as North American."""
    digits = re.sub(r"[\s().\-]", "", phone.strip())
    if not digits.startswith("+"):
        digits = "+1" + digits if len(digits) == 10 else "+" + digits
    if not re.fullmatch(r"\+[1-9]\d{7,14}", digits):
        raise BadPhoneNumberError(f"{phone!r} isn't a phone number (try +15551234567)")
    return digits


def _forget_conversation(db: Session) -> None:
    """What was said with the phone, and what it hadn't yet approved."""
    db.exec(delete(TextMessage))  # type: ignore[call-overload]
    db.exec(delete(HeldAction))  # type: ignore[call-overload]


def _forget_pending(db: Session) -> None:
    db.exec(delete(PhoneLink).where(PhoneLink.id == PENDING_PHONE))  # type: ignore[call-overload]


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()
