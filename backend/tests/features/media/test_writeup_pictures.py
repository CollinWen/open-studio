"""
Tests for write-up pictures: whole ones pass (a JPEG labelled png and missing
base64 padding included, as browsers allow); ones cut short, damaged or not a
picture are named; and storing a write-up with one is refused.
"""

import base64
import struct
import zlib

import pytest

from app.features.media import service
from app.features.media.writeup_pictures import find_broken_pictures


def _block(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


PNG = (
    b"\x89PNG\r\n\x1a\n" + _block(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
    + _block(b"IDAT", zlib.compress(b"\0\0")) + _block(b"IEND", b"")
)
JPEG = b"\xff\xd8\xff\xe0" + b"\0" * 20 + b"\xff\xda" + b"\x01" * 30 + b"\xff\xd9"
GIF = b"GIF89a" + b"\x01" * 20 + b";"
WEBP = b"RIFF" + struct.pack("<I", 20) + b"WEBP" + b"\x01" * 16


def _img(content: bytes, kind: str = "png", alt: str = "Net", drop: int = 0) -> str:
    text = base64.b64encode(content).decode()
    return f'<img src="data:image/{kind};base64,{text[: len(text) - drop]}" alt="{alt}">'


def test_whole_pictures_pass():
    assert find_broken_pictures(_img(PNG) + _img(JPEG) + _img(GIF, "gif") + _img(WEBP, "webp")) == []
    assert find_broken_pictures(_img(PNG).replace("=", "")) == []


@pytest.mark.parametrize("content", [PNG, JPEG, GIF, WEBP])
def test_a_picture_cut_short_is_named(content):
    assert find_broken_pictures("<p>a</p>" + _img(PNG, alt="") + _img(content[:-6])) == ['picture 2 ("Net")']


def test_dropped_characters_a_changed_byte_and_other_files_are_broken():
    changed = PNG.replace(b"IDAT", b"IDAT\x07")
    assert len(find_broken_pictures(_img(PNG, drop=7) + _img(changed) + _img(b"hello there"))) == 3


def test_a_write_up_with_a_broken_picture_is_not_stored(monkeypatch):
    stored = []
    monkeypatch.setattr(service, "save_writeup_file", lambda html: stored.append(html) or "url")
    with pytest.raises(service.BrokenPicturesError, match="picture 1"):
        service.store_writeup("<h1>Lamp</h1>" + _img(PNG[:-6]))
    assert stored == []
    assert service.store_writeup("<h1>Lamp</h1>" + _img(PNG)).url == "url"
