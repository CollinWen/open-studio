"""
Tests for the studio's own add-ons, search and read, run by the studio through
its door with stand-ins for OpenRouter's web search and the link readers:
both are built in and offer their action for the owner to pick; picked on, a
run calls SEARCH_WEB and READ_LINK and gets their results; a failure comes
back as "failed" with why, on the record; unpicked, they're refused.
"""

import uuid

import pytest

from conftest import ASSISTANT_BOARD, OWNER_HEADERS

from app.features.addons import studio_tools
from app.integrations.link_readers.link_details import LinkDetails, LinkReadError


@pytest.fixture
def web(monkeypatch):
    asked = []

    def search_web(query, max_results, model):
        asked.append((query, max_results))
        return {"answer": "Folding is old.", "results": [{"title": "Origami", "url": "https://example.com/o", "excerpt": "..."}]}

    def read_link(url):
        if "broken" in url:
            raise LinkReadError("That page didn't load (status 404).")
        return LinkDetails(url=url, title="A page", description="What it says", author="Someone", platform="example.com")

    monkeypatch.setattr(studio_tools, "search_web", search_web)
    monkeypatch.setattr(studio_tools, "read_link", read_link)
    monkeypatch.setattr(studio_tools, "read_page_text", lambda url, limit: "Every word of it.")
    monkeypatch.setattr(studio_tools.openrouter_http, "is_configured", lambda: True)
    return asked


def _run(client, picks):
    assistant = f"s-{uuid.uuid4().hex[:8]}"
    client.post("/api/assistants", json={
        "name": assistant, "boards": [ASSISTANT_BOARD], "addons": ["search", "read"], "addon_picks": picks,
    }, headers=OWNER_HEADERS)
    kit = client.post("/api/runs", json={"assistant": assistant, "boards": ["*"]}, headers=OWNER_HEADERS).json()
    return {"Authorization": f"Bearer {kit['token']}"}


def test_search_and_read_are_built_in_with_actions_to_pick(client):
    addons = {addon["name"]: addon for addon in client.get("/api/addons", headers=OWNER_HEADERS).json()}
    assert (addons["search"]["kind"], addons["search"]["built_in"], addons["read"]["kind"]) == ("studio", True, "studio")
    catalog = client.get("/api/addons/search/catalog", headers=OWNER_HEADERS).json()
    assert [(tool["tool"], tool["tags"]) for tool in catalog] == [("SEARCH_WEB", ["readOnlyHint"])]
    assert client.get("/api/addons/code/catalog", headers=OWNER_HEADERS).status_code == 400


def test_a_run_searches_and_reads_through_the_studio(client, web):
    headers = _run(client, {"search": {"SEARCH_WEB": "on"}, "read": {"READ_LINK": "on"}})
    assert [tool["tool"] for tool in client.get("/api/addon-tools", headers=headers).json()] == ["SEARCH_WEB", "READ_LINK"]
    found = client.post("/api/addon-tools/SEARCH_WEB", json={"arguments": {"query": "folding", "max_results": 50}}, headers=headers).json()
    assert found["state"] == "done" and found["data"]["results"][0]["url"] == "https://example.com/o"
    assert web == [("folding", 8)]
    read = client.post("/api/addon-tools/READ_LINK", json={"arguments": {"url": "https://example.com/o"}}, headers=headers).json()
    assert (read["data"]["title"], read["data"]["text"]) == ("A page", "Every word of it.")
    broken = client.post("/api/addon-tools/READ_LINK", json={"arguments": {"url": "https://example.com/broken"}}, headers=headers).json()
    assert (broken["state"], broken["error"]) == ("failed", "That page didn't load (status 404).")


def test_unpicked_studio_actions_are_refused(client, web):
    headers = _run(client, {"search": {"SEARCH_WEB": "on"}})
    assert client.post("/api/addon-tools/READ_LINK", json={"arguments": {"url": "https://x.org"}}, headers=headers).status_code == 403
