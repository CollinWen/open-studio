"""
Phone linking: how the owner links their phone to the studio and unlinks it.

The owner (signed in on the settings page) types their number; the studio
texts it a six-digit code from its own line; the owner types the code back on
the settings page. That proves they hold both the studio and the phone. Only
then do texts from that number reach the studio (service.py). A code works
for CODE_MINUTES and for CODE_TRIES wrong guesses; linking a new number, or
unlinking, forgets the old one and what was said with it.

Used by texting/routes.py.
"""

import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone

from sqlmodel import Session, delete

from app.config import settings
from app.features.texting.models import OWNER_PHONE, PhoneLink, TextMessage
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
    link = db.get(PhoneLink, OWNER_PHONE)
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
        raise TextingOffError("Texting is off: the studio has no Linq line (LINQ_API_KEY, LINQ_PHONE_NUMBER)")
    phone = normalize_phone(phone)
    code = f"{secrets.randbelow(1_000_000):06d}"
    chat_id = linq_client.send_text(phone, CODE_TEXT.format(code=code))
    _forget_phone(db)
    db.add(
        PhoneLink(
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
    link = db.get(PhoneLink, OWNER_PHONE)
    if link is None or link.state != "waiting" or not link.code_hash:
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
    link.state = "linked"
    link.code_hash = ""
    link.linked_at = datetime.now(timezone.utc)
    db.add(link)
    db.commit()
    try:
        linq_client.send_text(link.phone, LINKED_TEXT, link.chat_id)
    except linq_client.LinqError:
        pass  # Linked all the same; the welcome is only a courtesy.
    return describe_link(db)


def unlink(db: Session) -> PhoneLinkOut:
    _forget_phone(db)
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


def _forget_phone(db: Session) -> None:
    db.exec(delete(TextMessage))  # type: ignore[call-overload]
    db.exec(delete(PhoneLink))  # type: ignore[call-overload]


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()
