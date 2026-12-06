"""
Comment table: one comment in an entry's thread, written by the owner or an
assistant. Assistants comment to share a thought or a finding about an entry, or to
ask the owner a question; anyone answers by replying (reply_to). A question
is open until something replies to it. A comment can address teammates as
@name (mentions), which is how assistants hand each other work.

Comments go when their entry goes, and replies go with what they answer.
A comment is kept when its assistant is removed, signed with its name, like the
entries it added.
"""

import uuid
from datetime import datetime, timezone

from sqlmodel import JSON, Column, Field, SQLModel

# What a comment is: a plain comment (or a reply), a thought (a hunch, a doubt, a
# connection), a finding (something learned), or a question for the owner.
COMMENT_KINDS = ("comment", "thought", "finding", "question")


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Comment(SQLModel, table=True):
    __tablename__ = "entry_comment"

    id: str = Field(default_factory=lambda: uuid.uuid4().hex, primary_key=True)
    entry_id: str = Field(foreign_key="entry.id", ondelete="CASCADE", index=True)
    # "owner" or "assistant:<name>", like an entry's added_by.
    author: str = Field(index=True)
    kind: str = "comment"
    text: str
    # The comment this one answers, on the same entry; None to start a thread.
    reply_to: str | None = Field(default=None, foreign_key="entry_comment.id", ondelete="CASCADE")
    # Who it's addressed to: assistant names (and "owner"), from the @names in its text and the
    # writer of what it replies to (comments/mentions.py). Read back as each assistant's inbox.
    mentions: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    # The run it was written in (runs/models.py), when an assistant on a run token wrote it.
    run_id: str | None = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=_now, index=True)
