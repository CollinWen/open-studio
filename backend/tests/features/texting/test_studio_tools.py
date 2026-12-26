"""
Tests for the studio's texting tools, run as the model would run them: every
tool has a function spec; a problem (an unknown tool, a missing entry, a bad
argument) comes back as words, never an error; a long list is cut short and
still reads as JSON; a link is read to fill in an entry; entries are found, changed and commented
on as the owner; and a run can't start by text without PUBLIC_API_URL.
"""

import json

from sqlmodel import Session

from app.database import engine
from app.features.assistants import service as assistants_service
from app.features.capture.schemas import CapturedLink
from app.features.entries.schemas import MediaItem
from app.features.texting import changing_tools
from app.features.texting.studio_tools import TOOLS, run_tool, tool_specs


def call(name: str, **arguments) -> str:
    return run_tool(name, json.dumps(arguments))


def listed(name: str, **arguments) -> list:
    """A list tool's items, whether it came back whole or cut short."""
    answer = json.loads(call(name, **arguments))
    return answer["first"] if isinstance(answer, dict) else answer


def test_every_tool_has_a_function_spec():
    specs = tool_specs()
    assert {spec["function"]["name"] for spec in specs} == set(TOOLS)
    assert all(spec["type"] == "function" and spec["function"]["parameters"]["type"] == "object" for spec in specs)


def test_problems_come_back_as_words():
    assert call("delete_everything") == "Problem: there's no tool delete_everything"
    assert call("get_entry", entry_id="nope") == "Problem: No entry nope"
    assert call("get_entry").startswith("Problem:")  # entry_id missing
    assert run_tool("list_boards", "not json").startswith("Problem:")
    assert call("add_entry", title="x", board="no-such-board").startswith("Problem:")


def test_a_link_is_read_to_fill_in_an_entry(monkeypatch):
    captured = CapturedLink(source_url="https://example.com/kiln", title="A kiln build", description="How it was built.",
                            kind="link", source_name="Maker", occurred_at=None,
                            media=[MediaItem(type="image", url="https://example.com/kiln.jpg")])
    monkeypatch.setattr(changing_tools, "capture_link", lambda url: captured)
    added = json.loads(call("add_entry", source_url="https://example.com/kiln", media_urls=["/media/sent.jpeg"]))
    assert added["title"] == "A kiln build" and added["source_name"] == "Maker" and added["visibility"] == "private"
    entry = json.loads(call("get_entry", entry_id=added["id"]))
    assert [item["url"] for item in entry["media"]] == ["/media/sent.jpeg", "https://example.com/kiln.jpg"]


def test_entries_are_found_changed_and_commented_on_as_the_owner():
    added = json.loads(call("add_entry", title="Glaze test tiles", description="Six celadon tiles."))
    assert added["id"] in call("search_studio", query="celadon")
    changed = json.loads(call("update_entry", entry_id=added["id"], visibility="public", pinned=True))
    assert changed["visibility"] == "public" and changed["pinned"] is True
    assert call("update_entry", entry_id=added["id"]) == "Problem: Nothing to change"
    comment = json.loads(call("comment_on_entry", entry_id=added["id"], text="@scout find more like this"))
    assert comment["addressed_to"] == ["scout"]
    thread = json.loads(call("get_entry", entry_id=added["id"]))["comments"]
    assert thread[-1]["author"] == "owner" and thread[-1]["text"] == "@scout find more like this"


def test_a_run_needs_public_api_url_to_start_by_text():
    assert call("start_run", assistant="scout", task="look around") == (
        "Problem: Runs can't be started by text until PUBLIC_API_URL is set"
    )


def test_a_long_list_is_cut_short_and_still_reads_as_json():
    for number in range(40):
        call("add_entry", title=f"Long list {number}", description="x" * 300)
    answer = json.loads(call("list_recent_entries", limit=20))
    assert answer["left_out"] > 0 and len(answer["first"]) + answer["left_out"] == 20


def test_the_lists_read_as_the_owner():
    assert any(board["slug"] == "home" for board in listed("list_boards"))
    with Session(engine) as db:
        latest = assistants_service.list_assistants(db)[0].name
    assert listed("list_assistants")[0]["name"] == latest  # A long list keeps its first ones.
    assert all(run["assistant"] == "scout" for run in listed("list_runs", assistant="scout"))
    assert isinstance(listed("list_open_questions"), list)
    assert len(listed("list_recent_entries", limit=3)) == 3
