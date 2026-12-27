"""
Assistant server: the studio as an MCP server at /mcp, so any assistant (a Claude
terminal, a research bot) can read the studio and add to it with tools
instead of raw HTTP calls.

  claude mcp add --transport http open-studio https://api.yourdomain.com/mcp \
      --header "Authorization: Bearer <run token, from its kit>"

It answers each request on its own (no sessions kept between calls), so it
keeps working with many assistants at once and with more than one backend machine.
The tools are in board_tools.py, read_tools.py, write_tools.py,
chain_tools.py, comment_tools.py, team_tools.py (who the other assistants are), run_tools.py, lesson_tools.py (what an
assistant learns for its later runs), addon_tools.py (add-ons
that run through the studio, such as email) and lead_tools.py (a lead managing
the assistants it leads); how to use them well is in
skills/open-studio/SKILL.md. Mounted by main.py.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from app.assistant_server.board_tools import register_board_tools
from app.assistant_server.chain_tools import register_chain_tools
from app.assistant_server.comment_tools import register_comment_tools
from app.assistant_server.lead_tools import register_lead_tools
from app.assistant_server.lesson_tools import register_lesson_tools
from app.assistant_server.read_tools import register_read_tools
from app.assistant_server.run_tools import register_run_tools
from app.assistant_server.addon_tools import register_addon_tools
from app.assistant_server.team_tools import register_team_tools
from app.assistant_server.write_tools import register_write_tools

INSTRUCTIONS = """\
Open Studio is one person's collection of their work and interests: projects,
sketches, books, links, notes. It is split into boards, each a separate space
with its own focus. Assistants help a board grow by finding things that fit its
brief and connecting them into chains of work that build on each other.
Your token is a run: call get_my_run first; it says which boards and add-ons
you may use. Then get_board_brief for each board, and read_plans and
read_comments to see what the other assistants are doing. Work in the open:
set_status when you start, log_plan before each piece of work, and put what
you think, find or want to ask about an entry on it (comment_on_entry; a
question about no entry yet: ask_question). Comments are private to the
owner and assistants.
list_assistants shows your teammates; write @name in a comment to address one,
and read_comments(mentioning=<your name>) shows what they handed you.
search_studio before adding anything, write each description as "why it's
here" in plain sentences, and say what each find builds on. What you add
stays unlisted until the owner publishes it. AGENTS.md in your folder lists
your add-ons; for those that run through the studio (email, search),
list_addon_tools shows their tools and call_addon_tool runs one.
If the owner made you a lead, get_my_lead shows what you lead and may do; load
the leading-assistants skill before you change anything."""

studio_mcp = MCPServer(name="open-studio", instructions=INSTRUCTIONS)
register_board_tools(studio_mcp)
register_read_tools(studio_mcp)
register_write_tools(studio_mcp)
register_chain_tools(studio_mcp)
register_comment_tools(studio_mcp)
register_team_tools(studio_mcp)
register_run_tools(studio_mcp)
register_lesson_tools(studio_mcp)
register_addon_tools(studio_mcp)
register_lead_tools(studio_mcp)


def mount_assistant_server(app: FastAPI) -> None:
    """Serve the MCP endpoint at /mcp on the main app."""
    mcp_app = studio_mcp.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        json_response=True,
        # Callers prove who they are with a token, not by where they connect from.
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )
    app.router.routes.extend(mcp_app.routes)


@asynccontextmanager
async def run_assistant_server(_app: FastAPI) -> AsyncIterator[None]:
    """App lifespan: the MCP endpoint only answers while this is running."""
    async with studio_mcp.session_manager.run():
        yield
