"""
Entry API shapes: what the frontend sends to create or edit an entry,
and what it gets back. The embedding is never sent to the browser; what the
studio read from an entry (its readings) goes only to the owner, as EntryReading.
An entry's media may include a write-up (type html) only if the studio
stored it, so it was made safe on the way in (media/service.py). Every
address sent in (the source link, each media item's address and thumbnail)
must be a web address or a file the studio stored, so nothing like
javascript: can ever reach a page as a link or a frame. A kind sent in is
kept plain (lowercase, single spaces), so "Photo" and "photo" are one kind.
Stored entries are read back as they are; only what's sent in is checked.
"""

from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.integrations.media_storage import is_stored_writeup_url

Visibility = Literal["private", "unlisted", "public"]


def _assume_utc(value: datetime) -> datetime:
    """A plain date like "2024-05-01" has no timezone; treat it as UTC."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


UtcDatetime = Annotated[datetime, AfterValidator(_assume_utc)]


class MediaItem(BaseModel):
    """One picture, video or write-up in an entry.

    image: shown with <img>.  video: a video file.  embed: a player page in an
    iframe (YouTube, Drive video).  html: a write-up, shown in the site's own
    style. thumbnail_url is the still used as a cover.
    size_bytes is an uploaded file's size, sent by whoever uploaded it (the
    entry form, the iPhone share sheet) and shown on the entry page; 0 when
    unknown (linked media, uploads from before it was kept).
    """

    type: Literal["image", "video", "embed", "html"]
    url: str
    thumbnail_url: str = ""
    caption: str = ""
    size_bytes: int = Field(default=0, ge=0)


# A web address, or a file the studio stored (/media/<name> when stored on this machine).
WEB_ADDRESS_STARTS = ("http://", "https://", "/media/")


def _web_address(value: str | None) -> str | None:
    """The address without surrounding spaces; refused if it isn't a web address."""
    if not value:
        return value
    value = value.strip()
    if not value.lower().startswith(WEB_ADDRESS_STARTS):
        raise ValueError(f"Addresses must start with http:// or https://, not {value[:40]!r}")
    return value


def _checked_media(media: list[MediaItem] | None) -> list[MediaItem] | None:
    for item in media or []:
        if not item.url:
            raise ValueError("Every picture, video or write-up needs an address")
        item.url = _web_address(item.url)
        item.thumbnail_url = _web_address(item.thumbnail_url)
        if item.type == "html" and not is_stored_writeup_url(item.url):
            raise ValueError("A write-up must be stored by the studio first (attach_writeup, or upload the .html)")
    return media


def _plain_kind(value: str | None) -> str | None:
    """The kind in lowercase with single spaces; a blank kind is a note."""
    if value is None:
        return value
    return " ".join(value.lower().split()) or "note"


SentKind = Annotated[str, AfterValidator(_plain_kind)]
SentMedia = Annotated[list[MediaItem], AfterValidator(_checked_media)]
SentAddress = Annotated[str, AfterValidator(_web_address)]


class EntryCreate(BaseModel):
    """Assistants' entries are always saved unlisted, whatever `visibility` says."""

    title: str
    description: str = ""
    kind: SentKind = "note"
    source_name: str = ""
    source_url: SentAddress = ""
    media: SentMedia = []
    occurred_at: UtcDatetime | None = None
    visibility: Visibility = "private"
    board: str = "home"
    # Only the owner pins; an assistant's pinned is ignored.
    pinned: bool = False
    # Leave empty to have tags suggested automatically.
    tags: list[str] = []


class EntryUpdate(BaseModel):
    """Every field is optional: only the fields sent are changed."""

    title: str | None = None
    description: str | None = None
    kind: SentKind | None = None
    source_name: str | None = None
    source_url: SentAddress | None = None
    media: SentMedia | None = None
    occurred_at: UtcDatetime | None = None
    visibility: Visibility | None = None
    tags: list[str] | None = None
    board: str | None = None
    pinned: bool | None = None


class EntryOut(BaseModel):
    # Built straight from a stored Entry (routes and the assistant server's tools).
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str
    kind: str
    source_name: str
    source_url: str
    media: list[MediaItem]
    occurred_at: datetime
    created_at: datetime
    updated_at: datetime
    visibility: Visibility
    tags: list[str]
    added_by: str
    board: str
    pinned: bool


class ReadingPart(BaseModel):
    """What the studio read from one part of an entry: its source link, or one picture."""

    part: Literal["source", "picture"]
    address: str
    text: str


class EntryReading(BaseModel):
    """For the owner only: everything the studio read from an entry, and the exact text it embedded."""

    parts: list[ReadingPart]
    embedding_text: str
    has_embedding: bool
    embedding_model: str
    # False when the embedding was made by another model than the one set now, so it isn't compared.
    embedding_is_current: bool
    # True while a reading is queued or under way: refresh in a few seconds.
    waiting: bool


class EntryPage(BaseModel):
    """One page of entries, newest first. Pass next_cursor back to get the page after; null at the end."""

    entries: list[EntryOut]
    next_cursor: str | None
