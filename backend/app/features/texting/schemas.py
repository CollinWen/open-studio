"""
Texting API shapes: the owner's phone link as the settings page shows it,
and what the page sends to link a number and confirm its code.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class PhoneLinkOut(BaseModel):
    # False when the studio has no Linq line set up (LINQ_API_KEY, LINQ_PHONE_NUMBER, LINQ_WEBHOOK_SECRET):
    # nothing can be linked.
    texting_on: bool
    # The studio's own line: the number to text once linked.
    studio_number: str
    # "none": no phone. "waiting": a code was texted to `phone` (a phone already linked stays linked
    # meanwhile). "linked": texts from `phone` reach the studio.
    state: Literal["none", "waiting", "linked"]
    phone: str
    linked_at: datetime | None


class PhoneLinkStart(BaseModel):
    # How short is too short is phone_linking.normalize_phone's to say, in plain words.
    phone: str = Field(max_length=24)


class PhoneLinkConfirm(BaseModel):
    # Any wrong code, too short included, gets phone_linking's "That isn't the code".
    code: str = Field(max_length=12)
