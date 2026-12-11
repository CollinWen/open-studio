"""
Studio tools: the actions of the studio's own add-ons, run with the studio's
own keys so no sandbox holds one: search (SEARCH_WEB, through OpenRouter's web
plugin) and read (READ_LINK, through the link readers, which know YouTube,
GitHub, X, Instagram and Drive, plus any page's own words).

Each action is described the way Composio describes its tools (slug,
description, what it takes as a JSON schema), so the door (relay.py) and the
owner's picks treat both alike. Used by relay.py and service.py (an add-on's
catalog).
"""

from typing import Any

from app.config import settings
from app.integrations import openrouter_http
from app.integrations.link_readers.link_details import LinkReadError
from app.integrations.link_readers.page_text import read_page_text
from app.integrations.link_readers.read_link import read_link
from app.integrations.web_search import search_web

TOOLS: dict[str, list[dict[str, Any]]] = {
    "search": [{
        "slug": "SEARCH_WEB",
        "name": "Search the web",
        "description": "Search the web: a short answer and the pages that best answer a query, each with "
        "its title, address and a passage from it. Read a page in full with READ_LINK.",
        "tags": ["readOnlyHint"],
        "input_parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "What to search for, in plain words"},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 10, "description": "How many pages (default 5)"},
            },
            "required": ["query"],
        },
    }],
    "read": [{
        "slug": "READ_LINK",
        "name": "Read a link",
        "description": "Read one link: its title, author, date and summary (YouTube, GitHub, X, Instagram "
        "and Drive are read by their own readers), and the page's own words.",
        "tags": ["readOnlyHint"],
        "input_parameters": {
            "type": "object",
            "properties": {"url": {"type": "string", "description": "The address, starting with https://"}},
            "required": ["url"],
        },
    }],
}


class StudioToolError(Exception):
    """The action couldn't run, in words for the assistant."""


def tools_of(service: str) -> list[dict[str, Any]]:
    return TOOLS.get(service, [])


def run_tool(service: str, tool: str, arguments: dict[str, Any]) -> Any:
    """Run one action of the studio's own add-on `service`; what it gives back."""
    if tool == "SEARCH_WEB" and service == "search":
        return _search(arguments)
    if tool == "READ_LINK" and service == "read":
        return _read(arguments)
    raise StudioToolError(f"{tool} isn't an action of the studio's {service} add-on")


def _search(arguments: dict[str, Any]) -> Any:
    query = str(arguments.get("query", "")).strip()
    if not query:
        raise StudioToolError("SEARCH_WEB needs a query")
    if not openrouter_http.is_configured():
        raise StudioToolError("Search isn't set up in this studio (no OpenRouter key)")
    count = min(max(int(arguments.get("max_results") or 5), 1), settings.web_search_results_max)
    try:
        return search_web(query, count, settings.web_search_model)
    except Exception as error:  # the service's own failure, told to the assistant
        raise StudioToolError(f"Search failed: {error}") from error


def _read(arguments: dict[str, Any]) -> Any:
    url = str(arguments.get("url", "")).strip()
    try:
        details = read_link(url)
    except LinkReadError as error:
        raise StudioToolError(str(error)) from error
    try:
        text = read_page_text(details.url or url, settings.read_link_text_chars)
    except LinkReadError:
        text = ""
    return {
        "url": details.url,
        "title": details.title,
        "author": details.author,
        "platform": details.platform,
        "published_at": details.published_at.isoformat() if details.published_at else None,
        "summary": details.description,
        "text": text,
    }
