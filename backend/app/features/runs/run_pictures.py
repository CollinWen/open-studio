"""
Run pictures: the actual pictures a run is shown with its prompt, since a
description misses what a shape or a layout gets wrong: those of the entry
it's about (its own, a video's still, and the ones inside its write-ups), then,
for a run on one board, the covers of the entries the owner pinned there.

They're only chosen here, never changed or copied into the studio: one with a
web address is fetched by the sandbox (sandbox_script.py), any other is sent with
the setup. The harness attaches them (pi_setup.py) or the assistant opens them; a
model that can't see still has their descriptions in the prompt.
Used by runs/service.py.
"""

from dataclasses import dataclass
from pathlib import PurePosixPath
from urllib.parse import urlsplit

from sqlmodel import Session

from app.auth.viewer import Viewer
from app.features.entries import service as entries_service
from app.features.entries.entry_reading import picture_address
from app.features.entries.models import Entry
from app.features.media import service as media_service
from app.features.media.upload_check import FILE_STARTS
from app.features.runs.models import Run
from app.integrations import media_storage

PICTURES_FOLDER = ".open-studio/pictures"
# Each picture adds to every step's cost, so only a few.
ENTRY_PICTURES = 4
PINNED_PICTURES = 4
# Claude Code tells a picture by its name's ending.
PICTURE_ENDINGS = (".png", ".jpg", ".jpeg", ".gif", ".webp")


@dataclass(frozen=True)
class RunPicture:
    path: str
    # What it is, for the prompt.
    label: str
    # Where the sandbox fetches it; empty when `content` holds it.
    url: str = ""
    content: bytes = b""


def pick_pictures(db: Session, run: Run, boards: list[str]) -> list[RunPicture]:
    viewer = Viewer(role="assistant", assistant_name=run.assistant)
    pictures: list[RunPicture] = []
    about = entries_service.get_entry(db, run.about_entry_id, viewer) if run.about_entry_id else None
    if about is not None:
        found = _pictures_of(about, "entry")
        found += [
            RunPicture(f"{PICTURES_FOLDER}/writeup-{number}{_ending(content)}", _label(about, caption, "in its write-up"), content=content)
            for number, (content, caption) in enumerate(media_service.read_writeup_pictures(about.media), start=1)
        ]
        pictures += found[:ENTRY_PICTURES]
    if len(boards) == 1:
        entries = entries_service.list_entries(db, viewer, board=boards[0])
        pinned = [entry for entry in entries if entry.pinned and (about is None or entry.id != about.id)]
        covers = [cover for number, entry in enumerate(pinned, start=1) for cover in _pictures_of(entry, f"pinned-{number}")[:1]]
        pictures += covers[:PINNED_PICTURES]
    return pictures


def describe_pictures(pictures: list[RunPicture]) -> str:
    """What each picture is, for the prompt; "" for none."""
    if not pictures:
        return ""
    return "\n".join([
        "Pictures from the board, in your folder. If you can see pictures and they aren't already attached to this "
        "message, open them with your read tool before you judge any work (one that couldn't be fetched is missing):",
        *(f"- {picture.path}: {picture.label}" for picture in pictures),
    ])


def _pictures_of(entry: Entry, name: str) -> list[RunPicture]:
    """An entry's own pictures, a video's or embed's still included."""
    pictures = []
    for number, item in enumerate(entry.media, start=1):
        address = picture_address(item) or ""
        ending = PurePosixPath(urlsplit(address).path).suffix.lower()
        path = f"{PICTURES_FOLDER}/{name}-{number}{ending if ending in PICTURE_ENDINGS else '.jpg'}"
        label = _label(entry, item.get("caption", ""))
        content = media_storage.read_local_media_file(address) if address else None
        if content:
            pictures.append(RunPicture(path, label, content=content))
        elif address.startswith(("https://", "http://")):
            pictures.append(RunPicture(path, label, url=address))
    return pictures


def _ending(content: bytes) -> str:
    return next((ending for ending in (".png", ".gif", ".webp") if FILE_STARTS[ending](content)), ".jpg")


def _label(entry: Entry, caption: str, where: str = "") -> str:
    return ", ".join(part for part in (f'"{entry.title}" ({entry.id})', where, " ".join(caption.split())[:200]) if part)
