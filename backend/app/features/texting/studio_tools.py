"""
Studio tools: every tool the studio has when the owner texts it, and running
one the model asked for. A tool's answer goes back to the model as JSON (a long list cut short, saying
how much was left out); a
problem (no such entry, a bad board, a broken argument) goes back as words, so
the model can fix it or tell the owner, and the conversation never breaks.

Used by texting/conversation.py. The tools are reading_tools.py and changing_tools.py.
"""

import json
import logging
from typing import Any

from pydantic import ValidationError
from sqlmodel import Session

from app.database import engine
from app.features.texting.changing_tools import CHANGING_TOOLS
from app.features.texting.reading_tools import READING_TOOLS
from app.features.texting.tool_kit import ToolProblem

log = logging.getLogger(__name__)

TOOLS = {tool.name: tool for tool in READING_TOOLS + CHANGING_TOOLS}
# The longest answer handed back to the model, so one big list can't crowd out the conversation.
ANSWER_MAX_CHARACTERS = 8000


def tool_specs() -> list[dict[str, Any]]:
    return [tool.spec() for tool in TOOLS.values()]


def run_tool(name: str, arguments: str) -> str:
    tool = TOOLS.get(name)
    if tool is None:
        return f"Problem: there's no tool {name}"
    try:
        given = json.loads(arguments or "{}")
        if not isinstance(given, dict):
            raise ToolProblem("arguments must be an object")
        with Session(engine) as db:
            answer = tool.run(db, **given)
    except (ToolProblem, ValidationError, TypeError, ValueError) as problem:
        return f"Problem: {problem}"
    except Exception as error:
        log.exception("Texting tool %s failed", name)
        return f"Problem: {name} failed ({error.__class__.__name__})"
    return _fitted(answer)


def _fitted(answer: Any) -> str:
    """The answer as JSON, within ANSWER_MAX_CHARACTERS: a long list keeps its first items and says
    how many it left out, so what the model reads is always whole."""
    written = json.dumps(answer, default=str)
    if len(written) <= ANSWER_MAX_CHARACTERS or not isinstance(answer, list):
        return written[:ANSWER_MAX_CHARACTERS]
    kept = list(answer)
    while kept and len(json.dumps(kept, default=str)) > ANSWER_MAX_CHARACTERS - 100:
        kept.pop()
    return json.dumps({"first": kept, "left_out": len(answer) - len(kept)}, default=str)
