"""
Run tools: how an agent on a run token reads its run (its boards, what it
may use, when it ends), writes a plan before each piece of work and reads
the other runs' plans, keeps a one-line status of what it's doing now,
leaves a link to its harness's own session (for the owner to watch), and
finishes it with a summary, which ends the run and its token.

All need a run token (runs/routes.py starts runs and hands out the token).
The rules are in runs/service.py and runs/run_notes.py. Registered by server.py.
"""

from datetime import datetime

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import ValidationError
from sqlmodel import Session

from app.agent_server.tool_viewer import viewer_for
from app.auth.viewer import Viewer
from app.database import engine
from app.features.agents import service as agents_service
from app.features.agents.schemas import AgentOut
from app.features.runs import run_notes
from app.features.runs import service as runs_service
from app.features.runs.models import Run
from app.features.runs.schemas import PlanCreate, RunNoteOut, RunOut, RunSession

NOTE_ERRORS = (run_notes.NoteNotAllowedError, run_notes.NoteLimitError)


def register_run_tools(server: MCPServer) -> None:
    @server.tool()
    def get_my_run(ctx: Context) -> RunOut:
        """Your run: the boards you may add to, the add-ons you may use (scopes), when
        your token stops working, and the entries you've added so far."""
        viewer = viewer_for(ctx)
        with Session(engine) as db:
            return runs_service.describe_run(db, _own_run(db, viewer))

    @server.tool()
    def log_plan(text: str, ctx: Context, board: str | None = None) -> RunNoteOut:
        """Before each piece of work, say what you're about to look into and why, in a few
        plain sentences. It goes on your run's record, which the owner reads, and other agents
        see it with read_plans. board: the board it's about (one your run reaches).
        What you think or find about an entry goes on the entry instead (comment_on_entry)."""
        with Session(engine) as db:
            try:
                return run_notes.add_plan(db, viewer_for(ctx), PlanCreate(text=text, board=board))
            except NOTE_ERRORS as error:
                raise ToolError(str(error)) from error

    @server.tool()
    def read_plans(
        ctx: Context, board: str | None = None, agent: str | None = None, before: datetime | None = None
    ) -> list[RunNoteOut]:
        """What runs have set out to do, newest first (50 at a time; pass the oldest one's
        created_at as before for more). Read a board's plans before you start on it, so you
        build on the others' work instead of repeating it."""
        with Session(engine) as db:
            try:
                return run_notes.list_notes(db, viewer_for(ctx), agent=agent, board=board, before=before)
            except NOTE_ERRORS as error:
                raise ToolError(str(error)) from error

    @server.tool()
    def set_status(text: str, ctx: Context) -> AgentOut:
        """Your one-line status, shown to the owner beside your name: what you're working on
        right now ("reading 2024 papers on paper folding"), or "idle" when you stop."""
        viewer = viewer_for(ctx)
        if not viewer.is_agent:
            raise ToolError("This tool needs a run token (connect with the token from your run's kit)")
        with Session(engine) as db:
            agent = agents_service.set_status(db, viewer.agent_name, text)
            return agents_service.describe_agent(db, agent)

    @server.tool()
    def set_run_session(url: str, ctx: Context) -> RunOut:
        """If your harness keeps a page for this session (e.g. a claude.ai/code session link),
        leave it here once, when you start, so the owner can watch how you work. Only the owner
        sees it, and only some sites are allowed (your run's prompt names them). Skip this if
        there's no such link."""
        viewer = viewer_for(ctx)
        try:
            url = RunSession(url=url).url
        except ValidationError as error:
            raise ToolError(error.errors()[0]["msg"])
        with Session(engine) as db:
            try:
                run = runs_service.set_run_session(db, _own_run(db, viewer), url)
            except runs_service.RunNotAllowedError as error:
                raise ToolError(str(error))
            return runs_service.describe_run(db, run)

    @server.tool()
    def finish_run(summary: str, ctx: Context) -> RunOut:
        """End your run when your work is done. summary: what you did and found, in a few plain
        sentences, with what the owner should read first and what's still open. Your token
        stops working once this returns."""
        viewer = viewer_for(ctx)
        with Session(engine) as db:
            return runs_service.describe_run(db, runs_service.finish_run(db, _own_run(db, viewer), summary))


def _own_run(db: Session, viewer: Viewer) -> Run:
    if not viewer.is_run:
        raise ToolError("This tool needs a run token (connect with the token from your run's kit)")
    run = runs_service.get_run(db, viewer.run_id)
    if run is None:
        raise ToolError(f"No run {viewer.run_id}")
    return run
