"""
Board API shapes: what the owner sends to make or change a board (its name,
brief, assistants, and the view and sort it opens on), and what anyone gets back.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# Lowercase letters, digits and dashes, so a slug always works in a link.
SLUG_PATTERN = r"^[a-z0-9][a-z0-9-]{0,39}$"

# How a board can open: the frontend's views (features/grid/useBrowseParams.ts) and sorts.
BoardView = Literal["small", "medium", "large", "carousel", "rows"]
BoardSort = Literal["recent", "oldest", "title"]


class BoardCreate(BaseModel):
    slug: str = Field(pattern=SLUG_PATTERN)
    name: str
    description: str = ""
    assistants: list[str] = []
    default_view: BoardView = "medium"
    default_sort: BoardSort = "recent"


class BoardUpdate(BaseModel):
    """Every field is optional: only the fields sent are changed."""

    name: str | None = None
    description: str | None = None
    assistants: list[str] | None = None
    default_view: BoardView | None = None
    default_sort: BoardSort | None = None


class BoardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    description: str
    assistants: list[str]
    default_view: str
    default_sort: str
    created_at: datetime
