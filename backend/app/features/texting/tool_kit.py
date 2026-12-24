"""
Tool kit: what every texting tool is made of. A tool is a name, what it does
(for the model), its parameters (JSON Schema) and the function that does it,
always as the owner, through the features' own services. Also the short form
an entry takes in a tool's answer, with its link on the site.

The tools themselves are reading_tools.py and changing_tools.py; studio_tools.py
lists them and runs one.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.auth.viewer import Viewer
from app.config import settings
from app.features.entries.models import Entry

# Texts come from the linked phone, which only the owner can link, so they act as the owner.
OWNER = Viewer(role="owner")
DESCRIPTION_SHOWN = 400


class ToolProblem(Exception):
    """Something the model should hear back and can fix or tell the owner (no such entry, a bad board)."""


@dataclass(frozen=True)
class TextTool:
    name: str
    explains: str
    parameters: dict[str, Any]
    run: Callable[..., Any]

    def spec(self) -> dict[str, Any]:
        """The tool as an OpenRouter (OpenAI-style) function."""
        return {
            "type": "function",
            "function": {"name": self.name, "description": self.explains, "parameters": self.parameters},
        }


def parameters(properties: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    return {"type": "object", "properties": properties, "required": required or []}


def text(explains: str) -> dict[str, Any]:
    return {"type": "string", "description": explains}


def describe_entry(entry: Entry, full: bool = False) -> dict[str, Any]:
    description = entry.description if full else entry.description[:DESCRIPTION_SHOWN]
    return {
        "id": entry.id,
        "title": entry.title,
        "board": entry.board,
        "kind": entry.kind,
        "visibility": entry.visibility,
        "pinned": entry.pinned,
        "date": entry.occurred_at.date().isoformat(),
        "tags": entry.tags,
        "added_by": entry.added_by,
        "source_url": entry.source_url,
        "source_name": entry.source_name,
        "description": description,
        "link": site_link(f"/entry/{entry.id}"),
    }


def site_link(path: str) -> str:
    """An address on the site, to text back (the first FRONTEND_ORIGIN)."""
    origins = settings.frontend_origins
    return f"{origins[0].rstrip('/')}{path}" if origins else path
