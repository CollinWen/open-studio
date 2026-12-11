"""
Lead tools: how a lead manages the assistants it leads. get_my_lead first
(its grant as it stands, its assistants with their triggers and what their
runs are doing, the limits); then add an assistant, change one, set its
triggers, start a run for it, pause it, or remove one it made.

Only a lead's run may call them, and each does only what the owner's lead
grant allows, checked on every call (features/assistants/lead_rules.py);
the work is in features/assistants/lead_service.py, which notes every change
on the lead's run. How to lead well is skills/leading-assistants/.
Registered by server.py.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Literal

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError
from sqlmodel import Session

from app.assistant_server.tool_viewer import viewer_for
from app.database import engine
from app.features.addons.service import AddonsClashError, UnknownAddonsError
from app.features.assistants import lead_service
from app.features.assistants.lead_rules import LeadNotAllowedError
from app.features.assistants.schemas import (
    AssistantCreate,
    LeadAssistant,
    LeadChange,
    LeadOut,
    TriggerCreate,
    TriggerOut,
    TriggerUpdate,
)
from app.features.assistants.service import AssistantExistsError
from app.features.assistants.triggers import TriggerNotAllowedError, describe_trigger
from app.features.runs import service as runs_service
from app.features.runs.schemas import RunOut
from app.features.skills.service import SkillsUnavailableError, UnknownSkillsError

REFUSALS = (
    LeadNotAllowedError, AssistantExistsError, UnknownSkillsError, SkillsUnavailableError,
    UnknownAddonsError, AddonsClashError, TriggerNotAllowedError, ValidationError,
)


@contextmanager
def _as_tool_errors() -> Iterator[None]:
    try:
        yield
    except REFUSALS as error:
        raise ToolError(str(error)) from error


def register_lead_tools(server: MCPServer) -> None:
    @server.tool()
    def get_my_lead(ctx: Context) -> LeadOut:
        """For a lead: your lead grant as it stands now (the boards you lead, what you may and may not
        do), the assistants you lead (their settings, triggers and what their runs are doing), the
        add-ons you may give, and the limits on runs you start. Call it first, and again before a
        change: the owner may change your grant at any time."""
        with Session(engine) as db, _as_tool_errors():
            return lead_service.describe_lead(db, viewer_for(ctx))

    @server.tool()
    def create_assistant(
        name: str,
        description: str,
        manifest: str,
        boards: list[str],
        ctx: Context,
        skills: list[str] | None = None,
        addons: list[str] | None = None,
        addon_instructions: dict[str, str] | None = None,
        addon_picks: dict[str, dict[str, str]] | None = None,
    ) -> LeadAssistant:
        """For a lead ("create"): add an assistant you will lead. name: short, lowercase, with dashes.
        description: one line on what it's for. manifest: its standing job (objective, focus, which
        add-ons for what, what it hands back). boards: some of the boards you lead. skills: from the
        skill catalog; addons: some of your own, with how it should use each; addon_picks: what it may
        do with each that runs through the studio, {add-on: {action: "on" or "ask"}}, no more than your
        own picks (the rest is off). It arrives paused:
        resume it (set_assistant_paused) when it's ready, if your grant allows."""
        with Session(engine) as db, _as_tool_errors():
            data = AssistantCreate(
                name=name, description=description, manifest=manifest, boards=boards, skills=skills or [],
                addons=addons or [], addon_instructions=addon_instructions or {}, addon_picks=addon_picks or {},
            )
            return lead_service.create_led(db, viewer_for(ctx), data)

    @server.tool()
    def change_assistant(
        name: str,
        ctx: Context,
        description: str | None = None,
        manifest: str | None = None,
        skills: list[str] | None = None,
        boards: list[str] | None = None,
        addons: list[str] | None = None,
        addon_instructions: dict[str, str] | None = None,
        addon_picks: dict[str, dict[str, str]] | None = None,
    ) -> LeadAssistant:
        """For a lead: change an assistant you lead; only what you pass changes, and each list is the
        whole new list. description, manifest, skills need "change"; boards (you may add or take away
        only boards you lead), addons (only your own), addon_instructions and addon_picks (all at once,
        no more than your own picks) need "give". Picks apply at once; the rest reaches
        the assistant's next run, not one already going."""
        sent = {key: value for key, value in {
            "description": description, "manifest": manifest, "skills": skills, "boards": boards,
            "addons": addons, "addon_instructions": addon_instructions, "addon_picks": addon_picks,
        }.items() if value is not None}
        with Session(engine) as db, _as_tool_errors():
            return lead_service.change_led(db, viewer_for(ctx), name, LeadChange(**sent))

    @server.tool()
    def set_assistant_paused(name: str, paused: bool, ctx: Context) -> LeadAssistant:
        """For a lead ("pause"): pause an assistant you lead (its running runs stop being able to do
        anything, and nothing starts a new one) or resume it."""
        with Session(engine) as db, _as_tool_errors():
            return lead_service.set_led_paused(db, viewer_for(ctx), name, paused)

    @server.tool()
    def remove_assistant(name: str, ctx: Context) -> str:
        """For a lead ("remove"): remove an assistant you created (not one the owner handed you). Its
        tokens stop working; what it added and wrote stays."""
        with Session(engine) as db, _as_tool_errors():
            lead_service.remove_led(db, viewer_for(ctx), name)
            return f"Removed {name}."

    @server.tool()
    def add_trigger(
        name: str,
        kind: Literal["mention", "entry", "schedule"],
        ctx: Context,
        boards: list[str] | None = None,
        from_authors: list[str] | None = None,
        tags: list[str] | None = None,
        days: list[int] | None = None,
        time: str = "",
        instructions: str = "",
    ) -> TriggerOut:
        """For a lead ("triggers"): make something start a run for an assistant you lead on its own.
        kind: "mention" (someone writes @name), "entry" (a new entry on its boards, maybe only with
        some tags) or "schedule" (days, 0 is Monday, and a time "HH:MM" in UTC). boards: boards you
        lead that it's on (all of those when none are given). from_authors: only from these writers
        ("owner", assistant names). instructions: how it should respond, written into the run's task."""
        with Session(engine) as db, _as_tool_errors():
            data = TriggerCreate(
                kind=kind, boards=boards or [], from_authors=from_authors or [], tags=tags or [], days=days or [],
                time=time, instructions=instructions,
            )
            return describe_trigger(lead_service.add_led_trigger(db, viewer_for(ctx), name, data))

    @server.tool()
    def change_trigger(
        trigger_id: str,
        ctx: Context,
        boards: list[str] | None = None,
        from_authors: list[str] | None = None,
        tags: list[str] | None = None,
        days: list[int] | None = None,
        time: str | None = None,
        instructions: str | None = None,
        active: bool | None = None,
    ) -> TriggerOut:
        """For a lead ("triggers"): change a trigger of an assistant you lead (its id is in get_my_lead);
        only what you pass changes. active false turns it off without removing it."""
        sent = {key: value for key, value in {
            "boards": boards, "from_authors": from_authors, "tags": tags, "days": days, "time": time,
            "instructions": instructions, "active": active,
        }.items() if value is not None}
        with Session(engine) as db, _as_tool_errors():
            return describe_trigger(lead_service.change_led_trigger(db, viewer_for(ctx), trigger_id, TriggerUpdate(**sent)))

    @server.tool()
    def remove_trigger(trigger_id: str, ctx: Context) -> str:
        """For a lead ("triggers"): remove a trigger of an assistant you lead."""
        with Session(engine) as db, _as_tool_errors():
            lead_service.remove_led_trigger(db, viewer_for(ctx), trigger_id)
            return f"Removed trigger {trigger_id}."

    @server.tool()
    def start_assistant_run(name: str, task: str, ctx: Context) -> RunOut:
        """For a lead ("runs"): start a run now for an assistant you lead, on the studio's launcher, on
        the boards you both share. task: what this one session is for, in plain sentences, with what
        you want back and where (a comment on an entry, mentioning you). It's short, one hand-off
        deeper than yours, and limited per day (get_my_lead has the numbers)."""
        with Session(engine) as db, _as_tool_errors():
            run = lead_service.start_led_run(db, viewer_for(ctx), name, task)
            return runs_service.describe_run(db, run)
