"""
Web search: finds the pages that best answer a query, through OpenRouter's
web plugin (a model answers with the search results it was given, each cited
with its address, title and a passage). Uses the studio's OpenRouter key, so
searching needs no key of its own.

Knows nothing about assistants or add-ons: the studio's search add-on
(features/addons/studio_tools.py) calls it for a run.
"""

from typing import Any

from app.integrations.openrouter_http import post_to_openrouter

ASK = "Search the web for this, then answer in a few plain sentences, citing the pages you used:\n\n{query}"


def search_web(query: str, max_results: int, model: str) -> dict[str, Any]:
    """{"answer": a short answer, "results": [{"title", "url", "excerpt"}, ...]}, best first."""
    reply = post_to_openrouter(
        "/chat/completions",
        {
            "model": model,
            "messages": [{"role": "user", "content": ASK.format(query=query)}],
            "plugins": [{"id": "web", "max_results": max_results}],
            "max_tokens": 1024,
        },
    )
    message = reply["choices"][0]["message"]
    results, seen = [], set()
    for note in message.get("annotations") or []:
        cited = note.get("url_citation") or {}
        url = cited.get("url", "")
        if note.get("type") != "url_citation" or not url or url in seen:
            continue
        seen.add(url)
        results.append({"title": cited.get("title", ""), "url": url, "excerpt": cited.get("content", "")})
    return {"answer": message.get("content") or "", "results": results}
