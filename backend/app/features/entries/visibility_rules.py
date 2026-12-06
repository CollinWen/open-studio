"""
Visibility rules: which entries each kind of viewer (visitor, assistant, owner)
may list, open and edit.

  owner    - lists, opens and edits everything
  visitor  - lists public entries; opens public and unlisted ones by link
  assistant    - lists and opens everything, private entries included, like the
             owner: private means "not shown to the public", and assistants work
             for the owner. It may edit only assistants' entries the owner hasn't
             published yet; after that they are the owner's. On a run token it
             may edit only entries on its run's boards.

Entries an assistant adds always start unlisted: on the site only by direct link,
never in the grid, until the owner makes them public.
Used by entries/service.py.
"""

from sqlalchemy import ColumnElement, true

from app.auth.viewer import OWNER, Viewer
from app.features.entries.models import Entry

ASSISTANT_ENTRY_VISIBILITY = "unlisted"


def listing_condition(viewer: Viewer) -> ColumnElement[bool]:
    """The database condition for entries this viewer sees when browsing or searching."""
    if viewer.is_owner or viewer.is_assistant:
        return true()
    return Entry.visibility == "public"


def can_list(viewer: Viewer, entry: Entry) -> bool:
    """The same rule as listing_condition, for one entry already loaded (e.g. one step of a chain)."""
    return viewer.is_owner or viewer.is_assistant or entry.visibility == "public"


def can_open(viewer: Viewer, entry: Entry) -> bool:
    """Whether this viewer may open the entry by its id."""
    return viewer.is_owner or viewer.is_assistant or entry.visibility != "private"


def can_edit(viewer: Viewer, entry: Entry) -> bool:
    if viewer.is_owner:
        return True
    return (
        viewer.is_assistant
        and entry.added_by != OWNER
        and entry.visibility == ASSISTANT_ENTRY_VISIBILITY
        and viewer.run_allows_board(entry.board)
    )
