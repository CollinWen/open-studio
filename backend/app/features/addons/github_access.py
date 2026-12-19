"""
GitHub access: a run's short-lived GitHub token, reaching only the
repositories its github add-ons name. The run must name the add-on (its
token's scopes), its assistant must still have it, and the repositories
must be on it; GitHub then holds the token to exactly those, for an hour,
with only PERMISSIONS. So "which repositories may this assistant push to"
is answered on the add-on, once, and enforced by GitHub, not by asking the
assistant to behave.

In the sandbox, git asks for the token itself (sandbox/bin/git-credential-open-studio),
and gh through a wrapper; both call POST /api/addon-tools/github-token with
the run token. Each token counts as one add-on call (the hourly limit), and
lasts its hour even if the run finishes or its assistant is paused sooner.
A run that names no repositories is answered 404, and only then does the
sandbox fall back on GitHub credentials of its own.
Used by addons/routes.py. Signing the token: integrations/github_app.py.
"""

from sqlmodel import Session

from app.auth.assistant_write_limit import record_assistant_addon_call
from app.auth.viewer import Viewer
from app.features.addons import service as addons_service
from app.features.addons.models import Addon
from app.features.addons.schemas import GithubToken
from app.features.assistants import service as assistants_service
from app.integrations import github_app
from app.integrations.github_app import GithubAppError

# What a run may do in its repositories: read and push code, open issues and pull requests.
# Contents write reaches every branch GitHub doesn't protect, main included, and merging a pull
# request: protect main on each repository an add-on names (backend/README.md).
PERMISSIONS = {"contents": "write", "pull_requests": "write", "issues": "write"}


class GithubAccessRefusedError(Exception):
    """This run's repositories aren't under that owner (or it didn't say which), it has no live run
    token, or it's over its hourly limit."""


class NoRepositoriesError(GithubAccessRefusedError):
    """This run has no github add-on that names repositories: the only refusal after which the
    sandbox may fall back on credentials of its own (sandbox/bin/git-credential-open-studio)."""


class GithubAccessUnavailableError(Exception):
    """The studio's GitHub App isn't set up, or GitHub refused or couldn't be reached."""


def issue_github_token(db: Session, viewer: Viewer, owner: str = "") -> GithubToken:
    """A token for the run's repositories of one owner: the one asked for, or the only one it has."""
    repositories = run_repositories(db, viewer)
    if not repositories:
        raise NoRepositoriesError("This run has no github add-on that names repositories")
    by_owner: dict[str, list[str]] = {}
    for repository in repositories:
        account, name = repository.split("/", 1)
        by_owner.setdefault(account.lower(), []).append(name)
    if not owner and len(by_owner) > 1:
        raise GithubAccessRefusedError(f"Say which owner: this run's repositories are under {', '.join(sorted(by_owner))}")
    account = owner.lower() if owner else next(iter(by_owner))
    if account not in by_owner:
        raise GithubAccessRefusedError(f"None of this run's repositories are under {owner}")
    if not record_assistant_addon_call(viewer.assistant_name):
        raise GithubAccessRefusedError("Hourly add-on call limit reached for this assistant")
    try:
        token, expires_at = github_app.make_repository_token(account, by_owner[account], PERMISSIONS)
    except GithubAppError as error:
        raise GithubAccessUnavailableError(str(error)) from error
    return GithubToken(token=token, expires_at=expires_at, repositories=[f"{account}/{name}" for name in by_owner[account]])


def run_repositories(db: Session, viewer: Viewer) -> list[str]:
    """The repositories of the run's github add-ons: named in its token, still the assistant's, still defined."""
    if not viewer.is_run:
        raise GithubAccessRefusedError("A GitHub token needs a live run token (the one from your run's kit)")
    assistant = assistants_service.get_assistant(db, viewer.assistant_name)
    names = [name for name in (assistant.addons if assistant else []) if viewer.run_allows_addon(name)]
    addons: list[Addon] = addons_service.find_addons(db, names)
    found = [repo for addon in addons if (addon.kind, addon.service) == ("sandbox", "github") for repo in addon.repositories]
    return list(dict.fromkeys(found))
