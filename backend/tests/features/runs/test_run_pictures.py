"""
Tests for run pictures: a run about an entry is given that entry's pictures
(those inside its write-ups too) and its board's pinned covers, named in its
prompt and attached in Pi; one with a web address is fetched by the
sandbox, and one that can't be fetched, or isn't a picture, is left out
without stopping the run. A run with none starts as before.
"""

import base64
import os
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app.features.media import service as media_service
from conftest import OWNER_HEADERS
from features.media.test_writeup_pictures import _img
from features.runs.test_trigger_firing import _say, _team, fake_fly, started  # noqa: F401

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


@pytest.fixture
def web():
    """A site with one picture (/a.png), a page that isn't one (/page.png), and nothing else."""

    class Site(BaseHTTPRequestHandler):
        def do_GET(self):
            kinds = {"/a.png": "image/png", "/page.png": "text/html"}
            self.send_response(200 if self.path in kinds else 404)
            self.send_header("Content-Type", kinds.get(self.path, "text/plain"))
            self.end_headers()
            self.wfile.write(PNG)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def _mentioned_on(client, media, pinned_media=None):
    board, _, (helper, _) = _team(client, {"kind": "mention"})
    entry = {"board": board, "title": "Lamp", "tags": ["t"]}
    about = client.post("/api/entries", json={**entry, "media": media}, headers=OWNER_HEADERS).json()["id"]
    if pinned_media:
        pinned = {**entry, "title": "Best lamp", "pinned": True, "media": pinned_media}
        client.post("/api/entries", json=pinned, headers=OWNER_HEADERS)
    _say(client, OWNER_HEADERS, board, f"@{helper} look", entry_id=about)
    return {"Authorization": f"Bearer {started[-1]['env']['OPEN_STUDIO_TOKEN']}"}


def _image(url, caption=""):
    return {"type": "image", "url": url, "caption": caption}


def test_the_sandbox_gets_the_pictures_and_pi_is_shown_them(client, web, tmp_path):
    media = [_image(f"{web}/a.png", "from the side"), _image(f"{web}/page.png"), _image(f"{web}/gone.png")]
    headers = _mentioned_on(client, media, pinned_media=[_image(f"{web}/a.png")])
    script = client.get("/api/runs/current/sandbox.sh?harness=pi", headers=headers).text

    programs = tmp_path / "bin"
    programs.mkdir()
    (programs / "pi").write_text("#!/bin/sh\nprintf '%s\\n' \"$@\" > started-with.txt\n")
    (programs / "pi").chmod(0o755)
    env = {**os.environ, "PATH": f"{programs}:{os.environ['PATH']}", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1",
           "OPEN_STUDIO_TOKEN": headers["Authorization"].removeprefix("Bearer ")}
    done = subprocess.run(["sh"], input=script, cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr

    [folder] = tmp_path.glob("open-studio-run-*")
    pictures = sorted((folder / ".open-studio/pictures").iterdir())
    assert [picture.name for picture in pictures] == ["entry-1.png", "pinned-1-1.png"]
    assert pictures[0].read_bytes() == PNG
    started_with = (folder / "started-with.txt").read_text()
    assert "\n@.open-studio/pictures/entry-1.png\n@.open-studio/pictures/pinned-1-1.png\nYou are " in started_with
    assert 'entry-1.png: "Lamp"' in started_with and "from the side" in started_with and '"Best lamp"' in started_with


def test_the_pictures_inside_a_write_up_come_with_the_setup(client):
    stored = media_service.store_writeup(f"<h1>Net</h1>{_img(PNG, alt='The net, unfolded')}")
    headers = _mentioned_on(client, [{"type": "html", "url": stored.url}])
    files = {
        file["path"]: base64.b64decode(file["content_base64"])
        for file in client.get("/api/runs/current/sandbox?harness=claude_code", headers=headers).json()["files"]
    }
    assert files[".open-studio/pictures/writeup-1.png"] == PNG
    assert "The net, unfolded" in files[".open-studio/prompt.md"].decode()


def test_a_run_without_pictures_starts_as_before(client):
    setup = client.get("/api/runs/current/sandbox?harness=pi", headers=_mentioned_on(client, [])).json()
    assert setup["pictures"] == [] and "pictures" not in setup["command"]
