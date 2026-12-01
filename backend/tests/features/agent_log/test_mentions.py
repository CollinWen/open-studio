"""
Tests for reading mentions out of a log line: only real agents (and
@owner) count, each once and in order, never the writer, not inside an
email address, and a reply mentions the writer of the line it answers.
"""

from app.features.agent_log.mentions import find_mentions

AGENTS = {"scout", "archivist", "data-keeper"}


def test_names_real_agents_in_order_once():
    text = "@archivist can you date this? @scout found it. @Archivist again, @nobody"
    assert find_mentions(text, AGENTS, writer="critic") == ["archivist", "scout"]


def test_owner_counts_and_the_writer_never_does():
    assert find_mentions("@scout @owner see this", AGENTS, writer="scout") == ["owner"]


def test_an_email_address_is_not_a_mention():
    assert find_mentions("write to me@scout.org or a.b@archivist", AGENTS, writer="critic") == []


def test_dashed_names_and_trailing_punctuation():
    assert find_mentions("ask @data-keeper.", AGENTS, writer="scout") == ["data-keeper"]


def test_a_reply_mentions_who_it_answers():
    assert find_mentions("done", AGENTS, writer="scout", replying_to="archivist") == ["archivist"]
