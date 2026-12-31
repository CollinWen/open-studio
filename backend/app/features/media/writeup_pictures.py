"""
Write-up pictures: takes out the pictures in a write-up (so a run can be shown
them), and finds the ones that can't be shown, so a page whose drawings are broken is refused instead of stored. Pictures are
written into the file as base64, and an assistant that types one out by hand
easily drops a few characters.

It reads each file's own structure: the text decodes, it starts as a picture
does, and it's whole (a PNG's checksums, the end marks of the others). Damage
in the middle of a JPEG, GIF or WebP that leaves both ends intact isn't caught.
Used by media/service.py, on HTML that writeup_sanitizer.py has made safe.
"""

import base64
import binascii
import re
import zlib
from html import unescape

from app.features.media.upload_check import FILE_STARTS

# The sanitizer writes every tag the same way, with > and quotes escaped inside attributes.
PICTURE_TAG = re.compile(r"<img\b[^>]*>")
PICTURE_DATA = re.compile(r' src="data:image/[a-z]+;base64,([^"]*)"')
PICTURE_LABEL = re.compile(r' alt="([^"]*)"')
LABEL_MAX_LENGTH = 60


def find_broken_pictures(html: str) -> list[str]:
    """Each picture that can't be shown, by its place on the page and its alt text."""
    broken = []
    for number, tag in enumerate(PICTURE_TAG.findall(html), start=1):
        data = PICTURE_DATA.search(tag)
        if data is None or _is_whole_picture(_decode(data[1])):
            continue
        label = PICTURE_LABEL.search(tag)
        words = f' ("{unescape(label[1])[:LABEL_MAX_LENGTH]}")' if label and label[1] else ""
        broken.append(f"picture {number}{words}")
    return broken


def list_whole_pictures(html: str) -> list[tuple[bytes, str]]:
    """Each embedded picture that can be shown: its bytes and its alt text."""
    pictures = []
    for tag in PICTURE_TAG.findall(html):
        data, label = PICTURE_DATA.search(tag), PICTURE_LABEL.search(tag)
        content = _decode(data[1]) if data else b""
        if _is_whole_picture(content):
            pictures.append((content, unescape(label[1]) if label else ""))
    return pictures


def _decode(text: str) -> bytes:
    """The picture's bytes, as a browser reads them (padding may be missing); empty if it can't."""
    text = "".join(text.split())
    try:
        return base64.b64decode(text + "=" * (-len(text) % 4), validate=True)
    except binascii.Error:
        return b""


def _is_whole_picture(content: bytes) -> bool:
    # Browsers go by what a picture is, not what it's called, so a JPEG labelled png is fine.
    if FILE_STARTS[".png"](content):
        return _is_whole_png(content)
    if FILE_STARTS[".jpg"](content):
        scan = content.rfind(b"\xff\xda")
        return scan != -1 and content.find(b"\xff\xd9", scan) != -1
    if FILE_STARTS[".gif"](content):
        return content.rstrip(b"\0").endswith(b";")
    if FILE_STARTS[".webp"](content):
        return len(content) >= int.from_bytes(content[4:8], "little") + 8
    return False


def _is_whole_png(content: bytes) -> bool:
    """Every block is there and matches its checksum, through to the end block."""
    at, has_pixels = 8, False
    while at + 12 <= len(content):
        end = at + 8 + int.from_bytes(content[at : at + 4], "big")
        kind = content[at + 4 : at + 8]
        if end + 4 > len(content) or zlib.crc32(content[at + 4 : end]) != int.from_bytes(content[end : end + 4], "big"):
            return False
        if kind == b"IEND":
            return has_pixels
        has_pixels = has_pixels or kind == b"IDAT"
        at = end + 4
    return False
