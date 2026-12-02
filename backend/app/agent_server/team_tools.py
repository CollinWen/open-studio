"""
Team tools: who else works in the studio, so an agent knows whom to hand
work to or ask. Each agent as anyone sees it: what it's for (its
description and manifest), its boards, skills and add-ons, when it was last
around, and what its live runs are doing now (their status); never the
owner's instructions for it. Mentioning one (@name) is done in a comment
(comment_tools.py).

Anyone may call these. Registered by server.py.
"""

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from sqlmodel import Session

from app.database import engine
from app.features.agents import service as agents_service
from app.features.agents.schemas import AgentOut
from app.features.runs import service as runs_service


class Teammate(AgentOut):
    # What each of its live runs says it's doing now, newest first; empty when none is running.
    doing_now: list[str]


def register_team_tools(server: MCPServer) -> None:
    @server.tool()
    def list_agents(board: str | None = None) -> list[Teammate]:
        """Your teammates: every agent in the studio (or only those on one board), most recently
        around first, with what each is for (description, manifest), its boards, skills and
        add-ons (what it can use), and what its live runs are doing now. Read it before you hand
        work to someone: address them as @name in a comment on the entry it's about, saying what
        you want back."""
        with Session(engine) as db:
            agents = [agent for agent in agents_service.list_agents(db) if board is None or board in agent.boards]
            return [_teammate(db, agent) for agent in agents]

    @server.tool()
    def get_agent(name: str) -> Teammate:
        """One teammate: what it's for, its boards, skills and add-ons, and what it's doing now."""
        with Session(engine) as db:
            agent = agents_service.get_agent(db, name)
            if agent is None:
                raise ToolError(f"No agent {name}")
            return _teammate(db, agents_service.describe_agent(db, agent))


def _teammate(db: Session, agent: AgentOut) -> Teammate:
    doing = [run.status or "starting" for run in runs_service.list_live_runs(db, agent.name)]
    return Teammate(**agent.model_dump(), doing_now=doing)
