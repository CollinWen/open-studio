"""
Comment tools: how an agent talks with the owner about entries. It comments
on an entry's thread (a thought, a finding, a question, or a reply), asks a
question that needs an entry of its own, and reads comments, its own
questions included, to find the owner's answers.

Comments are private: only the owner and agents see them. Writing needs an
agent's run token (or the owner's); the rules are in comments/service.py.
Registered by server.py.
"""

from datetime import datetime

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from sqlmodel import Session

from app.agent_server.tool_viewer import viewer_for
from app.database import engine
from app.features.comments import service as comments_service
from app.features.comments.schemas import CommentCreate, CommentKind, CommentOut, QuestionCreate

COMMENT_ERRORS = (comments_service.CommentNotAllowedError, comments_service.CommentLimitError)


def register_comment_tools(server: MCPServer) -> None:
    @server.tool()
    def comment_on_entry(
        entry_id: str,
        text: str,
        ctx: Context,
        kind: CommentKind = "comment",
        reply_to: str | None = None,
    ) -> CommentOut:
        """Write on an entry's thread, on a board you're signed on to. The owner reads it there.

        kind: thought (a hunch, a doubt, a connection), finding (something you learned about
        it), question (something only the owner can decide: it stays open until answered),
        or comment (anything else, or a reply).
        reply_to: the id of the comment you're answering, on the same entry.
        text: a few plain sentences."""
        data = CommentCreate(entry_id=entry_id, kind=kind, text=text, reply_to=reply_to)
        with Session(engine) as db:
            try:
                return comments_service.add_comment(db, viewer_for(ctx), data)
            except COMMENT_ERRORS as error:
                raise ToolError(str(error)) from error

    @server.tool()
    def ask_question(board: str, question: str, ctx: Context, details: str = "") -> CommentOut:
        """Ask the owner something that isn't about any one entry yet. It becomes a note entry
        on the board (unlisted, like all you add), titled as the question, with the question as
        its first comment; the owner answers in its thread. For a question about an entry,
        use comment_on_entry with kind question instead.
        details: why you ask, and what hangs on the answer."""
        data = QuestionCreate(board=board, question=question, details=details)
        with Session(engine) as db:
            try:
                return comments_service.ask_question(db, viewer_for(ctx), data)
            except COMMENT_ERRORS as error:
                raise ToolError(str(error)) from error

    @server.tool()
    def read_comments(
        ctx: Context,
        entry_id: str | None = None,
        board: str | None = None,
        agent: str | None = None,
        kind: CommentKind | None = None,
        open_only: bool = False,
        words: str | None = None,
        before: datetime | None = None,
    ) -> list[CommentOut]:
        """Comments, newest first (one entry's thread oldest first), 50 at a time; pass the
        oldest one's created_at as before for more. Read a board's comments before you start on
        it, and your own questions (agent = your name, kind question) to find the owner's answers:
        a question with open false has a reply, which read_comments(entry_id=...) shows.
        open_only: only questions nobody has answered yet."""
        filters = comments_service.CommentFilters(
            entry_id=entry_id, agent=agent, board=board, kind=kind, open_only=open_only, words=words, before=before
        )
        with Session(engine) as db:
            try:
                return comments_service.list_comments(db, viewer_for(ctx), filters)
            except COMMENT_ERRORS as error:
                raise ToolError(str(error)) from error
