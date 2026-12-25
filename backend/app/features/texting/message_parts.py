"""
Message parts: what one incoming text says, read into words the studio can
act on. Text and links are taken as they are; a picture or video is stored
as sent (integrations/media_storage.py) so an entry can show it; a voice memo
is written down by the "voice" model (model_settings) and not kept.

On an iMessage line Linq already turns HEIC photos into JPEG and CAF voice
memos into M4A. What still arrives in a form the studio can't use (a HEIC photo
over SMS, a recording the voice model can't hear) is named in the message's
problems, with what to do, so the studio says so instead of keeping a file no
browser shows (media is never altered).

Used by texting/conversation.py.
"""

import base64
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.features.model_settings.current_models import model_for
from app.integrations import linq_client
from app.integrations.llm_client import ask_llm_about_audio
from app.integrations.media_storage import ALLOWED_EXTENSIONS, save_media_file
from app.integrations.openrouter_http import is_configured as openrouter_is_configured

log = logging.getLogger(__name__)

# Recording formats the voice model is sent; anything else is reported, not guessed at.
HEARD_FORMATS = {"m4a", "mp3", "wav", "aac", "ogg", "flac", "aiff"}
HEARD_MIME_FORMATS = {"audio/mp4": "m4a", "audio/x-m4a": "m4a", "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-wav": "wav"}
HEIC_EXTENSIONS = {".heic", ".heif"}

VOICE_PROMPT = (
    "Write down exactly what is said in this voice memo, in the speaker's own words, "
    "as plain text with no commentary. If nothing is said, answer with nothing."
)


@dataclass
class ReadMessage:
    # Everything said, as text: the words typed, links, and what voice memos said.
    text: str = ""
    # Pictures and videos sent with it, stored: (address, "image" or "video").
    media: list[tuple[str, str]] = field(default_factory=list)
    # What couldn't be read, to tell the model (and so the owner).
    problems: list[str] = field(default_factory=list)


def read_parts(parts: list[dict[str, Any]]) -> ReadMessage:
    read = ReadMessage()
    lines: list[str] = []
    for part in parts:
        kind = part.get("type")
        if kind in ("text", "link") and part.get("value"):
            lines.append(str(part["value"]))
        elif kind == "media":
            _read_media(part, read, lines)
    read.text = "\n".join(lines).strip()
    return read


def _read_media(part: dict[str, Any], read: ReadMessage, lines: list[str]) -> None:
    name = str(part.get("filename") or "attachment")
    mime = str(part.get("mime_type") or "")
    url = str(part.get("url") or "")
    try:
        extension = Path(name).suffix.lower()
        if mime.startswith("audio/"):
            audio_format = HEARD_MIME_FORMATS.get(mime) or extension.lstrip(".")
            if audio_format not in HEARD_FORMATS:
                read.problems.append(f"a recording in a format the studio can't hear ({name}); send it as a voice memo")
                return
            words = _hear(linq_client.fetch_attachment(url), audio_format)
            lines.append(f"(voice memo) {words}" if words else "(a voice memo with nothing said)")
            return
        if extension in HEIC_EXTENSIONS or mime in ("image/heic", "image/heif"):
            read.problems.append(
                f"a HEIC photo ({name}), which most browsers can't show, so it wasn't kept; send it as a JPEG "
                "(on an iPhone: Settings, Camera, Formats, Most Compatible)"
            )
            return
        if (mime.startswith("image/") or mime.startswith("video/")) and extension in ALLOWED_EXTENSIONS:
            stored = save_media_file(name, linq_client.fetch_attachment(url))
            read.media.append((stored, "video" if mime.startswith("video/") else "image"))
            return
        read.problems.append(f"a file the studio can't keep ({name})")
    except Exception as error:
        log.warning("Couldn't read the attachment %s: %s", name, error)
        read.problems.append(f"couldn't read {name}")


def _hear(audio: bytes, audio_format: str) -> str:
    if not openrouter_is_configured():
        raise RuntimeError("no OpenRouter key, so voice memos can't be heard")
    encoded = base64.b64encode(audio).decode()
    return ask_llm_about_audio(VOICE_PROMPT, "The voice memo:", encoded, audio_format, model_for("voice")).strip()
