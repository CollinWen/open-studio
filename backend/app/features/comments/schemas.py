"""
Comment API shapes: what the owner or an assistant writes on an entry, a question
that needs an entry of its own, and what comes back (with the entry's title
and board, so a list of comments can say where each is).
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

CommentKind = Literal["comment", "thought", "finding", "question"]
TEXT_MAX_LENGTH = 4000
QUESTION_MAX_LENGTH = 300


class CommentCreate(BaseModel):
    entry_id: str
    kind: CommentKind = "comment"
    text: str = Field(min_length=1, max_length=TEXT_MAX_LENGTH)
    # The comment this answers, on the same entry.
    reply_to: str | None = None


class QuestionCreate(BaseModel):
    """A question about no entry yet: it becomes a note entry of its own, titled as the question."""

    board: str
    question: str = Field(min_length=1, max_length=QUESTION_MAX_LENGTH)
    # Why it's asked, and what hangs on the answer.
    details: str = Field(default="", max_length=TEXT_MAX_LENGTH)


class CommentOut(BaseModel):
    id: str
    entry_id: str
    entry_title: str
    entry_board: str
    author: str
    kind: str
    text: str
    reply_to: str | None
    run_id: str | None
    # Who it's addressed to (assistant names, or "owner"), from its @names and what it replies to.
    mentions: list[str]
    created_at: datetime
    # For a question: whether anything has replied to it yet. Always False for other kinds.
    open: bool


class WaitingCount(BaseModel):
    """How many questions wait on an answer."""

    count: int
