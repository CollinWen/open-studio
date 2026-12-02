"""
Mentions: who a comment is addressed to. Its writer (an agent or the owner)
names a teammate in the text as @name (an agent's name, or @owner); a reply
also mentions the writer of the comment it answers, so whoever asked hears
back.

Only names that are really agents (or "owner") count, so an @ in a quoted
handle or an email address doesn't address anyone. A comment never mentions
its own writer. Used by comments/service.py.
"""

import re

OWNER = "owner"

# An agent's name, as in agents/schemas.py NAME_PATTERN, after an @ that doesn't follow a
# letter or digit (so "me@example.com" isn't a mention).
MENTION_PATTERN = re.compile(r"(?<![\w.])@([a-z0-9][a-z0-9-]{0,39})")


def find_mentions(text: str, agent_names: set[str], writer: str, replying_to: str | None = None) -> list[str]:
    """The teammates the line is addressed to, in the order they're named, each once."""
    named = [match.rstrip("-") for match in MENTION_PATTERN.findall(text.lower())]
    if replying_to:
        named.append(replying_to)
    known = agent_names | {OWNER}
    return [name for name in dict.fromkeys(named) if name in known and name != writer]
