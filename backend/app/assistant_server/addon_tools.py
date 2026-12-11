"""
Add-on tools: how an assistant on a run uses its add-ons that run through the
studio (search and read, run by the studio; email and the like, on Composio).
list_addon_tools shows the actions the owner picked for it and what each
takes; call_addon_tool calls one, which runs now, waits for the owner's
approval, or is refused; get_addon_call shows how a waiting one went. The
assistant never holds a key. Its AGENTS.md says which add-ons it has and how
the owner wants them used.

A few door tools rather than one MCP tool per action, so what an assistant
sees is decided per run, on every call, and its prompt stays small. The checks
and the record are in addons/relay.py. Registered by server.py.
"""

from typing import Any

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from sqlmodel import Session

from app.assistant_server.tool_viewer import viewer_for
from app.database import engine
from app.features.addons import call_record, relay
from app.features.addons.schemas import AddonCallOut, AddonCallResult, AddonTool


def register_addon_tools(server: MCPServer) -> None:
    @server.tool()
    def list_addon_tools(ctx: Context, query: str = "") -> list[AddonTool]:
        """The actions of your add-ons that run through the studio (search, read, email and the like;
        your AGENTS.md says which add-ons you have and how the owner wants them used): only those the
        owner picked for you, each with what it does, what it takes (a JSON schema) and whether it
        needs the owner's approval. `query` keeps those matching every word. Empty if none."""
        viewer = viewer_for(ctx)
        with Session(engine) as db:
            try:
                return relay.list_run_tools(db, viewer, query)
            except (relay.AddonRefusedError, relay.AddonUnavailableError) as error:
                raise ToolError(str(error))

    @server.tool()
    def call_addon_tool(tool: str, ctx: Context, arguments: dict[str, Any] | None = None) -> AddonCallResult:
        """Call one of your add-on actions (from list_addon_tools) with its arguments; you need no keys.
        Every call is recorded on your run for the owner. state "done": data is the result; "failed":
        it ran and `error` says why; "waiting": it needs the owner's approval, so carry on with other
        work and check later with get_addon_call(call_id). An action you weren't given is refused.
        Each call counts against your hourly limit."""
        viewer = viewer_for(ctx)
        with Session(engine) as db:
            try:
                return relay.call_run_tool(db, viewer, tool, arguments or {})
            except (relay.AddonRefusedError, relay.AddonUnavailableError) as error:
                raise ToolError(str(error))

    @server.tool()
    def get_addon_call(call_id: str, ctx: Context) -> AddonCallOut:
        """How one of your run's add-on calls went (call_id from call_addon_tool): "waiting" for the
        owner still, "done" with its result once they approved it, "declined" (reason says why if
        they gave one), "refused" or "failed"."""
        viewer = viewer_for(ctx)
        with Session(engine) as db:
            try:
                return call_record.describe_call(relay.get_run_call(db, viewer, call_id))
            except relay.AddonRefusedError as error:
                raise ToolError(str(error))
