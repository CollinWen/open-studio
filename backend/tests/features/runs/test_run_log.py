"""
Tests for a run's log: its sandbox adds lines while it's live, only the owner
reads them, the newest part is kept, the runs list says when each last logged,
and the log goes with a deleted run. Then sandbox/bin/studio-log itself: Pi's
and Claude Code's JSON output become readable lines, keys are blanked, and a
run that ended on a model error is reported as failed. And a call on a run's
token counts as activity.
"""

import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlmodel import Session

from app.database import engine
from app.features.runs import run_log
from app.features.runs.models import Run
from conftest import ASSISTANT_BOARD, OWNER_HEADERS, SCOUT_HEADERS

STUDIO_LOG = Path(__file__).resolve().parents[4] / "sandbox/bin/studio-log"


def _run(client) -> tuple[str, dict]:
    name = f"l-{uuid.uuid4().hex[:8]}"
    client.post("/api/assistants", json={"name": name, "boards": [ASSISTANT_BOARD]}, headers=OWNER_HEADERS)
    kit = client.post("/api/runs", json={"assistant": name, "boards": [ASSISTANT_BOARD]}, headers=OWNER_HEADERS).json()
    return kit["run"]["id"], {"Authorization": f"Bearer {kit['token']}"}


def test_the_sandbox_adds_lines_and_only_the_owner_reads_them(client):
    run_id, bearer = _run(client)
    url = f"/api/runs/{run_id}/log"
    assert client.get(url, headers=OWNER_HEADERS).json() == {"text": "", "trimmed": False, "updated_at": None}
    for line in ("one\n", "two\n"):
        assert client.post(url, json={"text": line}, headers=bearer).status_code == 204
    assert client.get(url, headers=OWNER_HEADERS).json()["text"] == "one\ntwo\n"
    assert client.get(url, headers=bearer).status_code == 401
    assert client.get(url).status_code == 401
    assert client.post(url, json={"text": "x"}, headers=SCOUT_HEADERS).status_code == 404
    listed = {run["id"]: run for run in client.get("/api/runs", headers=OWNER_HEADERS).json()}
    assert listed[run_id]["logged_at"] is not None

    client.post(f"/api/runs/{run_id}/finish", json={"summary": "done"}, headers=OWNER_HEADERS)
    assert client.post(url, json={"text": "late"}, headers=bearer).status_code in (401, 404)
    assert client.get(url, headers=OWNER_HEADERS).json()["text"] == "one\ntwo\n"


def test_only_the_newest_part_is_kept_and_it_goes_with_the_run(client, monkeypatch):
    monkeypatch.setattr(run_log, "LOG_KEPT", 20)
    run_id, bearer = _run(client)
    url = f"/api/runs/{run_id}/log"
    client.post(url, json={"text": "first line\nsecond line\nthird\n"}, headers=bearer)
    log = client.get(url, headers=OWNER_HEADERS).json()
    assert log["text"] == "second line\nthird\n" or log["text"] == "third\n"
    assert log["trimmed"] is True
    client.delete(f"/api/runs/{run_id}", headers=OWNER_HEADERS)
    assert client.get(url, headers=OWNER_HEADERS).status_code == 404
    with Session(engine) as db:
        assert run_log.read_log(db, run_id).text == ""


def test_any_call_on_its_token_counts_as_activity(client):
    run_id, bearer = _run(client)
    long_ago = datetime.now(timezone.utc) - timedelta(hours=5)
    with Session(engine) as db:
        run = db.get(Run, run_id)
        run.created_at = run.started_at = run.last_called_at = long_ago
        db.add(run)
        db.commit()
    seen = lambda: datetime.fromisoformat(client.get(f"/api/runs/{run_id}", headers=OWNER_HEADERS).json()["last_active_at"])  # noqa: E731
    assert seen() == long_ago
    client.get(f"/api/runs/{run_id}", headers=bearer)
    assert datetime.now(timezone.utc) - seen() < timedelta(minutes=1)


def _studio_log(tmp_path: Path, lines: list, **env: str) -> tuple[list[str], str]:
    """What studio-log prints for these lines (without the time each starts with), and its failed file.
    With no run id it sends nothing."""
    text = "\n".join(line if isinstance(line, str) else json.dumps(line) for line in lines) + "\n"
    failed = tmp_path / "failed"
    done = subprocess.run(
        [sys.executable, str(STUDIO_LOG), "", str(failed)],
        input=text, capture_output=True, text=True, timeout=30, env={"PATH": os.environ["PATH"], **env},
    )
    assert done.returncode == 0, done.stderr
    return [line[9:] for line in done.stdout.splitlines()], failed.read_text() if failed.exists() else ""


def _said(text: str, **fields) -> dict:
    return {"type": "message_end", "message": {"role": "assistant", "content": [{"type": "text", "text": text}], **fields}}


def test_pi_output_becomes_readable_and_keys_are_blanked(tmp_path):
    lines, failed = _studio_log(
        tmp_path,
        [
            "open-studio: run abc is set up",
            {"type": "agent_start"},
            {"type": "message_end", "message": {"role": "user", "content": "the prompt"}},
            _said("I'll read the brief.", stopReason="toolUse"),
            {"type": "tool_execution_start", "toolName": "mcp__open_studio__get_board_brief", "args": {"slug": "bread"}},
            {"type": "tool_execution_end", "result": {"content": [{"type": "text", "text": "key hunter2hunter2 and\nsk-or-v1-abcdefgh"}]}, "isError": False},
            {"type": "tool_execution_end", "result": {"content": [{"type": "text", "text": "no such file"}]}, "isError": True},
        ],
        OPENROUTER_API_KEY="hunter2hunter2",
    )
    assert lines == [
        "open-studio: run abc is set up",
        "I'll read the brief.",
        '→ get_board_brief {"slug": "bread"}',
        "  ✓ key [key] and [key]",
        "  ✗ no such file",
    ]
    assert failed == ""


def test_a_model_error_is_reported_unless_pi_got_past_it(tmp_path):
    error = _said("", stopReason="error", errorMessage="402 out of credits")
    lines, failed = _studio_log(tmp_path, [error])
    assert failed == "402 out of credits" and lines[-1] == "stopped on an error: 402 out of credits"
    (tmp_path / "failed").unlink()
    assert _studio_log(tmp_path, [error, _said("Done.", stopReason="stop")])[1] == ""


def test_claude_code_output_becomes_readable(tmp_path):
    lines, failed = _studio_log(
        tmp_path,
        [
            {"type": "system", "subtype": "init"},
            {"type": "assistant", "message": {"content": [{"type": "text", "text": "Looking."}, {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "content": "a.txt"}]}},
            {"type": "result", "subtype": "success", "is_error": False, "result": "Looking."},
        ],
    )
    assert lines == ["Looking.", '→ Bash {"command": "ls"}', "  ✓ a.txt"] and failed == ""
