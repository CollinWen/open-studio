"""
Tests for GitHub access, with a stand-in for the studio's GitHub App: only
a github add-on of the sandbox names repositories, set when it's defined
and changed later; a run whose assistant has such an add-on gets a token for
exactly its repositories (and AGENTS.md names them), with the permissions
the studio allows; a run that names none is told so apart (404), and a
visitor, or a run whose repositories span owners without saying which, is
refused; and the app not being set up says so.
"""

import base64
import uuid

import pytest
from conftest import ASSISTANT_BOARD, OWNER_HEADERS

from app.features.addons import github_access
from app.integrations import github_app


@pytest.fixture
def app_tokens(monkeypatch):
    """A stand-in GitHub App that records what each token was asked for."""
    asked: list[tuple[str, list[str], dict]] = []

    def make(owner, names, permissions):
        asked.append((owner, names, permissions))
        return f"ghs_{owner}", github_app.datetime(2026, 12, 18, 12)

    monkeypatch.setattr(github_access.github_app, "make_repository_token", make)
    return asked


def _github_addon(client, repositories) -> str:
    name = f"gh-{uuid.uuid4().hex[:8]}"
    body = {"name": name, "kind": "sandbox", "service": "github", "repositories": repositories}
    response = client.post("/api/addons", json=body, headers=OWNER_HEADERS)
    assert response.status_code == 200, response.text
    return name


def _run_with(client, addons) -> dict:
    name = f"g-{uuid.uuid4().hex[:8]}"
    assistant = {"name": name, "boards": [ASSISTANT_BOARD], "addons": addons}
    assert client.post("/api/assistants", json=assistant, headers=OWNER_HEADERS).status_code == 200
    kit = client.post("/api/runs", json={"assistant": name, "boards": [ASSISTANT_BOARD]}, headers=OWNER_HEADERS).json()
    return kit


def _token(client, kit, owner=""):
    return client.post(f"/api/addon-tools/github-token?owner={owner}", headers={"Authorization": f"Bearer {kit['token']}"})


def test_only_a_github_add_on_names_repositories_and_they_can_change(client):
    name = _github_addon(client, ["CollinWen/lamps"])
    gmail = {"name": f"m-{uuid.uuid4().hex[:8]}", "kind": "composio", "service": "gmail", "repositories": ["a/b"]}
    assert client.post("/api/addons", json=gmail, headers=OWNER_HEADERS).status_code == 422
    assert client.post("/api/addons", json={**gmail, "kind": "sandbox", "service": "github", "repositories": ["not a repo"]}, headers=OWNER_HEADERS).status_code == 422

    changed = client.patch(f"/api/addons/{name}", json={"repositories": ["CollinWen/lamps", "CollinWen/nets"]}, headers=OWNER_HEADERS)
    assert changed.json()["repositories"] == ["CollinWen/lamps", "CollinWen/nets"] and changed.json()["guide"]
    assert client.patch("/api/addons/code", json={"repositories": ["a/b"]}, headers=OWNER_HEADERS).status_code == 400


def test_a_run_gets_a_token_for_exactly_its_repositories(client, app_tokens):
    addon = _github_addon(client, ["CollinWen/lamps", "CollinWen/nets"])
    kit = _run_with(client, [addon])

    reply = _token(client, kit)

    assert reply.status_code == 200, reply.text
    assert reply.json()["token"] == "ghs_collinwen"
    assert reply.json()["repositories"] == ["collinwen/lamps", "collinwen/nets"]
    assert app_tokens == [("collinwen", ["lamps", "nets"], github_access.PERMISSIONS)]
    setup = client.get(f"/api/runs/{kit['run']['id']}/sandbox?harness=claude_code", headers=OWNER_HEADERS).json()
    claude_md = next(base64.b64decode(f["content_base64"]).decode() for f in setup["files"] if f["path"] == "CLAUDE.md")
    assert "reaches only: CollinWen/lamps, CollinWen/nets" in claude_md


def test_no_repositories_another_owner_or_no_run_is_refused(client, app_tokens):
    # Naming none is its own answer: only then may the sandbox use credentials of its own.
    plain = _run_with(client, ["github"])
    assert _token(client, plain).status_code == 404
    assert client.post("/api/addon-tools/github-token").status_code == 403

    two_owners = _run_with(client, [_github_addon(client, ["CollinWen/lamps", "someone/else"])])
    unsaid = _token(client, two_owners)
    assert unsaid.status_code == 403 and "which owner" in unsaid.json()["detail"]
    assert _token(client, two_owners, owner="someone").json()["repositories"] == ["someone/else"]
    assert _token(client, two_owners, owner="nobody").status_code == 403


def test_without_the_studios_github_app_it_says_so(client):
    kit = _run_with(client, [_github_addon(client, ["CollinWen/lamps"])])
    reply = _token(client, kit)
    assert reply.status_code == 503 and "GitHub App" in reply.json()["detail"]
