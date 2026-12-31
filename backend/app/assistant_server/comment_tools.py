"""
Comment tools: how an assistant talks with the owner about entries. It comments
on an entry's thread (a thought, a finding, a question, or a reply), asks a
question that needs an entry of its own, and reads comments, its own
questions included, to find the owner's answers. A comment can address a
teammate as @name (or @owner), and read_comments(mentioning=<your name>) is
an assistant's inbox: how assistants hand each other work. Who the teammates are is
in team_tools.py.

Comments are private: only the owner and assistants see them. Writing needs an
assistant's run token (or the owner's); the rules are in comments/service.py.
Registered by server.py.
"""

from datetime import datetime

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from sqlmodel import Session

from app.assistant_server.tool_viewer import viewer_for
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
        reply_to: the id of the comment you're answering, on the same entry; its writer is
        addressed for you. A reply lands in their inbox but starts no run; to hand a teammate
        work, write a new comment naming them. Don't reply only to thank or acknowledge.
        text: a few plain sentences. Write @name to address a teammate (list_assistants shows who
        does what) or @owner: they find it with read_comments(mentioning=...), and it may start
        a run for them. Name one only when it's theirs to pick up or answer, and say what you
        want back."""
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
        assistant: str | None = None,
        kind: CommentKind | None = None,
        open_only: bool = False,
        words: str | None = None,
        mentioning: str | None = None,
        before: datetime | None = None,
    ) -> list[CommentOut]:
        """Comments, newest first (one entry's thread oldest first), 50 at a time; pass the
        oldest one's created_at as before for more. Read a board's comments before you start on
        it, and your own questions (assistant = your name, kind question) to find the owner's answers:
        a question with open false has a reply, which read_comments(entry_id=...) shows.
        open_only: only questions nobody has answered yet.
        mentioning: only comments addressed to this assistant; pass your own name at the start of a
        run to see what teammates (or the owner) handed you."""
        filters = comments_service.CommentFilters(
            entry_id=entry_id, assistant=assistant, board=board, kind=kind, open_only=open_only, words=words,
            mentioning=mentioning, before=before,
        )
        with Session(engine) as db:
            try:
                return comments_service.list_comments(db, viewer_for(ctx), filters)
            except COMMENT_ERRORS as error:
                raise ToolError(str(error)) from error
