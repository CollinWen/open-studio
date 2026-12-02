"""
Team tools: who else works in the studio, so an agent knows whom to hand
work to or ask. Each agent as anyone sees it: what it's for (its
description and manifest), its boards, skills and add-ons, its status and
when it was last around; never the owner's instructions for it. Mentioning
one (@name) is done in a comment (comment_tools.py).

Anyone may call these. Registered by server.py.
"""

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from sqlmodel import Session

from app.database import engine
from app.features.agents import service as agents_service
from app.features.agents.schemas import AgentOut


def register_team_tools(server: MCPServer) -> None:
    @server.tool()
    def list_agents(board: str | None = None) -> list[AgentOut]:
        """Your teammates: every agent in the studio (or only those on one board), most recently
        around first, with what each is for (description, manifest), its boards, skills and
        add-ons (what it can use), and its status. Read it before you hand work to someone:
        address them as @name in a comment on the entry it's about, saying what you want back."""
        with Session(engine) as db:
            agents = agents_service.list_agents(db)
        return [agent for agent in agents if board is None or board in agent.boards]

    @server.tool()
    def get_agent(name: str) -> AgentOut:
        """One teammate: what it's for, its boards, skills and add-ons, and its status."""
        with Session(engine) as db:
            agent = agents_service.get_agent(db, name)
            if agent is None:
                raise ToolError(f"No agent {name}")
            return agents_service.describe_agent(db, agent)
