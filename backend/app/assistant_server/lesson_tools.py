"""
Lesson tools: how an assistant on a run saves a lesson for its own later runs,
or forgets one. Its lessons are already in its prompt, so there is no tool to
read them.

The rules (how many, how long, noted on the run) are in
features/assistants/lessons.py; when a lesson is worth saving is
skills/self-learning/. Registered by server.py.
"""

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from sqlmodel import Session

from app.assistant_server.tool_viewer import viewer_for
from app.database import engine
from app.features.assistants import lessons
from app.features.assistants.schemas import LessonOut


def register_lesson_tools(server: MCPServer) -> None:
    @server.tool()
    def save_lesson(lesson: str, because: str, ctx: Context, replaces: str = "") -> list[LessonOut]:
        """Save one instruction to yourself, written into the prompt of each of your later runs.
        Read the self-learning skill first: most runs save nothing.
        lesson: what to do and when it applies, in a sentence.  because: what happened that
        taught you this, with the entry's id.  replaces: the id of a lesson of yours this
        one takes the place of. Returns your lessons as they stand."""
        with Session(engine) as db:
            try:
                return lessons.save_lesson(db, viewer_for(ctx), lesson, because, replaces)
            except lessons.LessonNotAllowedError as error:
                raise ToolError(str(error)) from error

    @server.tool()
    def forget_lesson(lesson_id: str, because: str, ctx: Context) -> list[LessonOut]:
        """Drop one of your lessons that is wrong, out of date or said elsewhere now.
        because: why. Returns the ones you still have."""
        with Session(engine) as db:
            try:
                return lessons.forget_own_lesson(db, viewer_for(ctx), lesson_id, because)
            except lessons.LessonNotAllowedError as error:
                raise ToolError(str(error)) from error
