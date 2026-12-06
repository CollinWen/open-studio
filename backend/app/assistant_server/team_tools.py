"""
Team tools: who else works in the studio, so an assistant knows whom to hand
work to or ask. Each assistant as anyone sees it: what it's for (its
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
from app.features.assistants import service as assistants_service
from app.features.assistants.schemas import AssistantOut
from app.features.runs import service as runs_service


class Teammate(AssistantOut):
    # What each of its live runs says it's doing now, newest first; empty when none is running.
    doing_now: list[str]


def register_team_tools(server: MCPServer) -> None:
    @server.tool()
    def list_assistants(board: str | None = None) -> list[Teammate]:
        """Your teammates: every assistant in the studio (or only those on one board), most recently
        around first, with what each is for (description, manifest), its boards, skills and
        add-ons (what it can use), and what its live runs are doing now. Read it before you hand
        work to someone: address them as @name in a comment on the entry it's about, saying what
        you want back."""
        with Session(engine) as db:
            assistants = [assistant for assistant in assistants_service.list_assistants(db) if board is None or board in assistant.boards]
            return [_teammate(db, assistant) for assistant in assistants]

    @server.tool()
    def get_assistant(name: str) -> Teammate:
        """One teammate: what it's for, its boards, skills and add-ons, and what it's doing now."""
        with Session(engine) as db:
            assistant = assistants_service.get_assistant(db, name)
            if assistant is None:
                raise ToolError(f"No assistant {name}")
            return _teammate(db, assistants_service.describe_assistant(db, assistant))


def _teammate(db: Session, assistant: AssistantOut) -> Teammate:
    doing = [run.status or "starting" for run in runs_service.list_live_runs(db, assistant.name)]
    return Teammate(**assistant.model_dump(), doing_now=doing)
