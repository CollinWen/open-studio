"""
Add-on API shapes: what the owner sends to define or change an add-on, what
comes back, connecting one to its account, a toolkit's tools for the owner
to look through, and what an assistant sees of its add-ons' tools and a call.

A Composio add-on's service is Composio's own toolkit slug ("gmail") and its
tools are Composio's tool slugs ("GMAIL_CREATE_EMAIL_DRAFT").
"""

import re
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.features.addons.sandbox_addons import SANDBOX_SERVICES

# Lowercase letters, digits and dashes, like an assistant's name.
AddonName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{0,39}$")]
TOOLKIT_SLUG = r"^[a-z0-9][a-z0-9_]{0,59}$"
# A GitHub repository as "owner/name", the way GitHub writes it.
RepositoryName = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")]
REPOSITORIES_MAX = 20
GUIDE_MAX_LENGTH = 20_000

AddonKind = Literal["sandbox", "composio"]


class AddonCreate(BaseModel):
    name: AddonName
    kind: AddonKind
    # "web", "code", "github" or "browser" for a sandbox add-on (sandbox_addons.py); a Composio toolkit slug otherwise.
    service: str
    # Left out: a guide written from its kind's template, to edit later.
    guide: str | None = Field(default=None, max_length=GUIDE_MAX_LENGTH)
    # Only for a github add-on: the repositories its runs get a token for (empty: the sandbox's own).
    repositories: list[RepositoryName] = Field(default=[], max_length=REPOSITORIES_MAX)

    @model_validator(mode="after")
    def _service_fits_kind(self) -> "AddonCreate":
        if self.kind == "sandbox" and self.service not in SANDBOX_SERVICES:
            raise ValueError(f"A sandbox add-on's service is one of: {', '.join(SANDBOX_SERVICES)}")
        if self.kind == "composio" and not re.match(TOOLKIT_SLUG, self.service):
            raise ValueError("A Composio add-on's service is a toolkit slug, e.g. gmail")
        if self.repositories and (self.kind, self.service) != ("sandbox", "github"):
            raise ValueError("Only a github add-on of the sandbox names repositories")
        return self


class AddonUpdate(BaseModel):
    """Only the fields sent change: its guide, and a github add-on's repositories. Its kind and
    service stay (assistants know it by them); its account changes by connecting it again."""

    guide: str | None = Field(default=None, max_length=GUIDE_MAX_LENGTH)
    repositories: list[RepositoryName] | None = Field(default=None, max_length=REPOSITORIES_MAX)


class AddonOut(BaseModel):
    name: str
    kind: str
    service: str
    account: str
    guide: str
    repositories: list[str]
    created_at: datetime
    # Built in (the sandbox's own, sandbox_addons.py): can't be removed.
    built_in: bool


class ConnectRequest(BaseModel):
    # The studio page to come back to after signing in on Composio's page.
    return_url: str = Field(max_length=500)


class ConnectLink(BaseModel):
    # Composio's own sign-in page for this toolkit.
    url: str


class ConnectionSave(BaseModel):
    connected_account_id: str = Field(min_length=1, max_length=100)


class CatalogTool(BaseModel):
    """One tool of a Composio toolkit, for the owner looking through an add-on."""

    tool: str
    name: str
    description: str
    # Composio's hint of what it does: readOnlyHint, createHint, updateHint, destructiveHint.
    tags: list[str]


class AddonTool(BaseModel):
    """One tool a run may call, as its assistant sees it."""

    tool: str
    addon: str
    description: str
    # What it takes, as a JSON schema.
    input_schema: dict[str, Any]


class AddonCall(BaseModel):
    arguments: dict[str, Any] = {}


class GithubToken(BaseModel):
    """A short-lived GitHub token for a run, reaching only its github add-ons' repositories of one owner."""

    token: str
    expires_at: datetime
    repositories: list[str]


class AddonCallResult(BaseModel):
    tool: str
    # False when the tool ran but failed (error says why).
    successful: bool
    data: Any = None
    error: str | None = None
