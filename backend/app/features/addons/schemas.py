"""
Add-on API shapes: what the owner sends to define or change an add-on, what
comes back, connecting one to its account, an add-on's actions for the owner
to pick from, what an assistant sees of its add-ons' tools and a call, the
record of calls and the owner's answer to one waiting on them.

A Composio add-on's service is Composio's own toolkit slug ("gmail") and its
tools are Composio's tool slugs ("GMAIL_CREATE_EMAIL_DRAFT").
"""

import re
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

# Lowercase letters, digits and dashes, like an assistant's name.
AddonName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{0,39}$")]
# The sandbox's own tools an add-on of kind "sandbox" can stand for.
SANDBOX_SERVICES = ("web", "code", "github")
TOOLKIT_SLUG = r"^[a-z0-9][a-z0-9_]{0,59}$"
GUIDE_MAX_LENGTH = 20_000

AddonKind = Literal["sandbox", "studio", "composio"]
# The studio's own tools an add-on of kind "studio" can stand for (addons/studio_tools.py).
STUDIO_SERVICES = ("search", "read")
# An action's name: Composio's tool slug ("GMAIL_SEND_EMAIL") or one of the studio's own ("SEARCH_WEB").
ToolName = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_]{1,100}$")]
# What an assistant may do with each add-on that runs through the studio: on or ask per action.
AddonPicks = dict[AddonName, dict[ToolName, Literal["on", "ask"]]]


class AddonCreate(BaseModel):
    name: AddonName
    kind: AddonKind
    # "web", "code" or "github" for a sandbox add-on; "search" or "read" for a studio one;
    # a Composio toolkit slug otherwise.
    service: str
    # Left out: a guide written from its kind's template, to edit later.
    guide: str | None = Field(default=None, max_length=GUIDE_MAX_LENGTH)

    @model_validator(mode="after")
    def _service_fits_kind(self) -> "AddonCreate":
        if self.kind == "sandbox" and self.service not in SANDBOX_SERVICES:
            raise ValueError(f"A sandbox add-on's service is one of: {', '.join(SANDBOX_SERVICES)}")
        if self.kind == "studio" and self.service not in STUDIO_SERVICES:
            raise ValueError(f"A studio add-on's service is one of: {', '.join(STUDIO_SERVICES)}")
        if self.kind == "composio" and not re.match(TOOLKIT_SLUG, self.service):
            raise ValueError("A Composio add-on's service is a toolkit slug, e.g. gmail")
        return self


class AddonUpdate(BaseModel):
    """Only the guide changes here. Its kind and service stay (assistants know it by them);
    its account changes by connecting it again."""

    guide: str = Field(max_length=GUIDE_MAX_LENGTH)


class AddonOut(BaseModel):
    name: str
    kind: str
    service: str
    account: str
    guide: str
    created_at: datetime
    # Built in (web, code, github, search, read): can't be removed.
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
    """One tool a run may call (the owner picked it on or ask), as its assistant sees it."""

    tool: str
    addon: str
    description: str
    # What it takes, as a JSON schema.
    input_schema: dict[str, Any]
    # Picked "ask": a call waits for the owner to approve it (get_addon_call shows how it went).
    needs_approval: bool = False


class AddonCall(BaseModel):
    arguments: dict[str, Any] = {}


class AddonCallResult(BaseModel):
    tool: str
    # The call's line on the run's record; get_addon_call(call_id) shows a waiting one's outcome.
    call_id: str
    # "done", "failed" (it ran, and the service said why in error) or "waiting" (for the owner).
    state: Literal["done", "failed", "waiting"]
    # True only when it ran and worked.
    successful: bool
    data: Any = None
    error: str | None = None


AddonCallState = Literal["done", "failed", "refused", "waiting", "declined"]


class AddonCallOut(BaseModel):
    """One line of a run's record of add-on calls, for the owner and (its own) for the run."""

    id: str
    run_id: str
    assistant: str
    addon: str
    tool: str
    arguments: dict[str, Any]
    state: AddonCallState
    reason: str
    # What came back, kept only for a call the owner approved later.
    result: Any = None
    created_at: datetime
    answered_at: datetime | None


class AddonCallAnswer(BaseModel):
    """The owner's answer to a waiting call: approve runs it now, as its run; otherwise it's declined."""

    approve: bool
    # Optional: why not, for the assistant.
    reason: str = Field(default="", max_length=500)
