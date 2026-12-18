"""
GitHub App client: short-lived tokens from the studio's own GitHub App,
each reaching only the repositories asked for, with only the permissions
asked for, for an hour (GitHub's limit). The app's id and private key are
GITHUB_APP_ID and GITHUB_APP_PRIVATE_KEY; which installation a repository
belongs to is asked of GitHub (the app must be installed on that account,
with access to the repository), so no installation id is set by hand.

Knows nothing about runs or add-ons: addons/github_access.py decides which
repositories a run may have a token for. The private key never leaves the
backend; only the tokens it signs for do.
"""

import ssl
import time
from datetime import datetime

import httpx
import jwt
import truststore

from app.config import settings

TIMEOUT_SECONDS = 20
API = "https://api.github.com"
# GitHub accepts an app's own token for at most 10 minutes; issued a minute early for clock drift.
APP_TOKEN_SECONDS = 9 * 60

_ssl_context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
# Which installation each account's repositories are under, once asked.
_installations: dict[str, int] = {}


class GithubAppError(Exception):
    """The app isn't set up, GitHub couldn't be reached, or it refused (e.g. not installed there)."""


class GithubAppNotFoundError(GithubAppError):
    """GitHub answered 404: no such installation (or the app isn't installed where asked)."""


def is_configured() -> bool:
    return bool(settings.github_app_id and settings.github_app_private_key)


def make_repository_token(owner: str, names: list[str], permissions: dict[str, str]) -> tuple[str, datetime]:
    """A token for these repositories of one owner (names without the owner), and when it stops working."""
    if not is_configured():
        raise GithubAppError("No GitHub App set up (GITHUB_APP_ID and GITHUB_APP_PRIVATE_KEY)")
    body = {"repositories": names, "permissions": permissions}
    try:
        reply = _request("POST", f"/app/installations/{_installation_of(owner, names[0])}/access_tokens", json=body)
    except GithubAppNotFoundError:
        # Installed again since it was asked: the remembered id is gone, so ask once more.
        _installations.pop(owner.lower(), None)
        reply = _request("POST", f"/app/installations/{_installation_of(owner, names[0])}/access_tokens", json=body)
    return reply["token"], datetime.fromisoformat(reply["expires_at"].replace("Z", "+00:00"))


def make_app_jwt(now: float | None = None) -> str:
    """The app's own token, signed with its private key, for asking GitHub as the app."""
    issued = int(now if now is not None else time.time()) - 60
    claims = {"iat": issued, "exp": issued + APP_TOKEN_SECONDS, "iss": str(settings.github_app_id)}
    # Kept in an environment variable, a PEM's line breaks often arrive written as \n.
    key = settings.github_app_private_key.replace("\\n", "\n")
    try:
        return jwt.encode(claims, key, algorithm="RS256")
    except (jwt.PyJWTError, ValueError, TypeError) as error:
        raise GithubAppError(f"The GitHub App's private key can't be read (GITHUB_APP_PRIVATE_KEY): {error}") from error


def forget_installations() -> None:
    _installations.clear()


def _installation_of(owner: str, name: str) -> int:
    if owner.lower() not in _installations:
        reply = _request("GET", f"/repos/{owner}/{name}/installation")
        _installations[owner.lower()] = reply["id"]
    return _installations[owner.lower()]


def _request(method: str, path: str, json: dict | None = None) -> dict:
    headers = {"Authorization": f"Bearer {make_app_jwt()}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    try:
        with httpx.Client(timeout=TIMEOUT_SECONDS, verify=_ssl_context) as client:
            response = client.request(method, f"{API}{path}", headers=headers, json=json)
    except httpx.HTTPError as error:
        raise GithubAppError(f"Couldn't reach GitHub: {error}") from error
    if response.status_code == 404 and path.endswith("/installation"):
        raise GithubAppNotFoundError(f"The studio's GitHub App isn't installed where {path.split('/')[2]}/{path.split('/')[3]} is")
    if response.status_code >= 400:
        error = GithubAppNotFoundError if response.status_code == 404 else GithubAppError
        raise error(f"GitHub refused ({response.status_code}): {_message_of(response)}")
    try:
        return response.json()
    except ValueError as error:
        raise GithubAppError(f"GitHub answered with something that isn't JSON ({response.status_code})") from error


def _message_of(response: httpx.Response) -> str:
    """GitHub's own message when it sent one as JSON; else the status's reason (an HTML error page says nothing useful)."""
    try:
        return response.json().get("message") or response.reason_phrase
    except ValueError:
        return response.reason_phrase
