"""
Test setup: points the app at a throwaway data folder, sets a known owner
token, adds two assistants (scout, archivist) on a board they may add to and
issues each a token for all its boards (a run), and turns OpenRouter, Linq and the Fly launcher off so tests never make network calls
or cost money, and reads entries and starts sandboxes and answers texts right away instead of in
the background.
Must run before the app is imported, which is why it sets environment variables at the top.
"""

import os
from collections.abc import Iterator
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="open-studio-test-")
os.environ["OWNER_TOKEN"] = "test-owner-token"
os.environ["OPENROUTER_API_KEY"] = ""
os.environ["READ_IN_BACKGROUND"] = "false"
os.environ["LAUNCH_IN_BACKGROUND"] = "false"
os.environ["FLY_API_TOKEN"] = ""
os.environ["RUN_CLOCK"] = "false"
os.environ["TEXT_IN_BACKGROUND"] = "false"
os.environ["LINQ_API_KEY"] = ""
os.environ["ASSISTANT_WRITES_PER_HOUR"] = "5"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.auth.assistant_write_limit import forget_assistant_writes  # noqa: E402
from app.main import app  # noqa: E402

OWNER_HEADERS = {"Authorization": "Bearer test-owner-token"}

# A board both test assistants are signed on to. Assistants can't add to the home board.
ASSISTANT_BOARD = "research"


def issue_token(assistant: str, boards: list[str] | None = None, **fields) -> dict:
    """Headers for a new token (an open run) for this assistant, on its boards (all by default)."""
    body = {"assistant": assistant, "boards": boards or ["*"], **fields}
    response = TestClient(app).post("/api/runs", json=body, headers=OWNER_HEADERS)
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _add_test_assistants() -> None:
    setup = TestClient(app)
    for name in ("scout", "archivist"):
        setup.post("/api/assistants", json={"name": name}, headers=OWNER_HEADERS)
    board = {"slug": ASSISTANT_BOARD, "name": "Research", "assistants": ["scout", "archivist"]}
    setup.post("/api/boards", json=board, headers=OWNER_HEADERS)


_add_test_assistants()
SCOUT_HEADERS = issue_token("scout")
ARCHIVIST_HEADERS = issue_token("archivist")


@pytest.fixture(autouse=True)
def fresh_assistant_write_limits():
    forget_assistant_writes()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(scope="session")
def running_client() -> Iterator[TestClient]:
    """A client with the app's startup run, which the assistant server (/mcp) needs.
    The assistant server can only start once per process, hence one shared client."""
    with TestClient(app) as started:
        yield started
