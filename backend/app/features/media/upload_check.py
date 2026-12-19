"""
Upload check: what an assistant may upload to the studio's media, so its
pictures (a render, a screenshot, a photo of the work) can be an entry's
cover. A picture or video, under ASSISTANT_UPLOAD_MAX_BYTES, whose first
bytes really are that kind of file: a file named .png has to be a PNG, so
nothing else is served under a picture's name. The owner's uploads aren't
checked (media is never altered, and the owner knows what they upload).

Used by media/routes.py. The file is stored untouched either way
(integrations/media_storage.py).
"""

from pathlib import Path

from app.config import settings


class UploadRefusedError(ValueError):
    pass


def _is_webp(start: bytes) -> bool:
    return start[:4] == b"RIFF" and start[8:12] == b"WEBP"


def _is_mp4(start: bytes) -> bool:
    return start[4:8] == b"ftyp"


# How each kind of file an assistant may upload begins.
FILE_STARTS = {
    ".png": lambda start: start.startswith(b"\x89PNG\r\n\x1a\n"),
    ".jpg": lambda start: start.startswith(b"\xff\xd8\xff"),
    ".jpeg": lambda start: start.startswith(b"\xff\xd8\xff"),
    ".gif": lambda start: start[:6] in (b"GIF87a", b"GIF89a"),
    ".webp": _is_webp,
    ".mp4": _is_mp4,
    ".webm": lambda start: start.startswith(b"\x1a\x45\xdf\xa3"),
}


def check_assistant_upload(name: str, content: bytes) -> None:
    """Raises UploadRefusedError, saying why, unless this is a picture or video an assistant may upload."""
    extension = Path(name).suffix.lower()
    if extension not in FILE_STARTS:
        kinds = ", ".join(sorted(FILE_STARTS))
        raise UploadRefusedError(f"An assistant may upload pictures and videos ({kinds}); write-ups go through attach_writeup")
    if len(content) > settings.assistant_upload_max_bytes:
        limit = settings.assistant_upload_max_bytes // 1_000_000
        raise UploadRefusedError(f"An assistant's upload can be at most {limit} MB")
    if not FILE_STARTS[extension](content[:16]):
        raise UploadRefusedError(f"This file isn't a {extension[1:]}: its contents don't match its name")
