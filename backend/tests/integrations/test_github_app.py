"""
Tests for the GitHub App client, against a stand-in transport (never the
network): the app's own token is signed with its private key (a PEM written
with \\n works too) and lasts under GitHub's ten minutes; a repository token
asks GitHub once which installation an owner's repositories are under, then
asks for exactly those repositories and permissions, and asks again once
when the app was installed anew; an app not installed there, an error page
that isn't JSON, a key that can't be read, or no app at all are
GithubAppErrors that say why.
"""

import json
from dataclasses import replace

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.integrations import github_app

REAL_CLIENT = httpx.Client
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PEM = KEY.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()


@pytest.fixture
def github(monkeypatch):
    """The client set up with a test app, its requests going to the stand-in."""
    seen: list[httpx.Request] = []
    replies: dict[str, httpx.Response] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return replies.get(request.url.path, httpx.Response(404, json={"message": "Not Found"}))

    monkeypatch.setattr(github_app, "settings", replace(github_app.settings, github_app_id="123", github_app_private_key=PEM.replace("\n", "\\n")))
    monkeypatch.setattr(github_app.httpx, "Client", lambda **options: REAL_CLIENT(transport=httpx.MockTransport(handler)))
    github_app.forget_installations()
    return seen, replies


def test_the_apps_own_token_is_signed_with_its_key_and_short(github):
    claims = jwt.decode(github_app.make_app_jwt(now=1_000_000), KEY.public_key(), algorithms=["RS256"], options={"verify_exp": False})
    assert claims["iss"] == "123"
    assert claims["exp"] - claims["iat"] <= 600 and claims["iat"] < 1_000_000


def test_a_token_reaches_only_the_repositories_and_permissions_asked_for(github):
    seen, replies = github
    replies["/repos/collinwen/lamps/installation"] = httpx.Response(200, json={"id": 77})
    replies["/app/installations/77/access_tokens"] = httpx.Response(201, json={"token": "ghs_x", "expires_at": "2026-12-18T12:00:00Z"})

    token, expires = github_app.make_repository_token("collinwen", ["lamps", "nets"], {"contents": "write"})
    github_app.make_repository_token("CollinWen", ["lamps"], {"contents": "write"})

    assert token == "ghs_x" and expires.year == 2026 and expires.tzinfo is not None
    asked = json.loads(seen[1].content)
    assert asked == {"repositories": ["lamps", "nets"], "permissions": {"contents": "write"}}
    assert seen[1].headers["Authorization"].startswith("Bearer ey")
    # The installation is asked for once per owner, whatever its letter case.
    assert [request.url.path for request in seen].count("/repos/collinwen/lamps/installation") == 1


def test_an_app_not_installed_there_or_not_set_up_says_so(github, monkeypatch):
    with pytest.raises(github_app.GithubAppError, match="isn't installed"):
        github_app.make_repository_token("someone", ["thing"], {"contents": "write"})
    monkeypatch.setattr(github_app, "settings", replace(github_app.settings, github_app_private_key=""))
    with pytest.raises(github_app.GithubAppError, match="No GitHub App"):
        github_app.make_repository_token("collinwen", ["lamps"], {"contents": "write"})


def test_a_reinstalled_app_is_found_again(github):
    seen, replies = github
    replies["/repos/collinwen/lamps/installation"] = httpx.Response(200, json={"id": 77})
    replies["/app/installations/77/access_tokens"] = httpx.Response(201, json={"token": "old", "expires_at": "2026-12-18T12:00:00Z"})
    github_app.make_repository_token("collinwen", ["lamps"], {"contents": "write"})

    # Removed and installed again: the old installation is gone, the new one has another id.
    replies["/app/installations/77/access_tokens"] = httpx.Response(404, json={"message": "Not Found"})
    replies["/repos/collinwen/lamps/installation"] = httpx.Response(200, json={"id": 78})
    replies["/app/installations/78/access_tokens"] = httpx.Response(201, json={"token": "new", "expires_at": "2026-12-18T12:00:00Z"})
    assert github_app.make_repository_token("collinwen", ["lamps"], {"contents": "write"})[0] == "new"


def test_an_error_page_or_an_unreadable_key_says_so(github, monkeypatch):
    _, replies = github
    replies["/repos/collinwen/lamps/installation"] = httpx.Response(502, text="<html>Bad gateway</html>")
    with pytest.raises(github_app.GithubAppError, match="502"):
        github_app.make_repository_token("collinwen", ["lamps"], {"contents": "write"})
    monkeypatch.setattr(github_app, "settings", replace(github_app.settings, github_app_private_key="not a key"))
    with pytest.raises(github_app.GithubAppError, match="can't be read"):
        github_app.make_repository_token("collinwen", ["lamps"], {"contents": "write"})
