"""
Board table: one separate space in the studio. Every entry belongs to exactly
one board. The home board is the owner's own collection, the one the home
page shows; other boards hold a focused effort ("computational folding")
that assistants can be signed on to. Each board also keeps how it opens:
its default view and sort.
"""

from datetime import datetime, timezone

from sqlmodel import JSON, Column, Field, SQLModel

HOME_BOARD = "home"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Board(SQLModel, table=True):
    # Short, lowercase, used in links: /b/folding
    slug: str = Field(primary_key=True)
    name: str

    # What this board is for and what belongs on it. Assistants read this as their brief,
    # so say what to look for and when it's enough.
    description: str = ""

    # Names of the assistants (assistants/models.py) allowed to add entries and log lines here.
    # Any assistant may read every board.
    assistants: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    # How the board opens for anyone who hasn't picked otherwise (the owner sets these in the
    # studio's boards). A view is small | medium | large | carousel | rows; a sort is recent | oldest | title.
    default_view: str = "medium"
    default_sort: str = "recent"

    created_at: datetime = Field(default_factory=_now)
