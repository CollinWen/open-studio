"""
Board removal: deleting a board, and deciding what happens to its entries.

The owner picks one of two: move them to home (the work is kept, now in the
owner's own collection), or delete them with the board (their comments and
"builds on" links go with them). Home itself can't be deleted. Its assistants
are signed off it with the board, no lead leads it any more, and a trigger
watching only that board is turned off (assistants/service.py).

Used by boards/routes.py. Kept apart from boards/service.py because it reaches
into entries and assistants, which themselves read boards through that file.
"""

from sqlmodel import Session

from app.features.assistants import service as assistants_service
from app.features.boards.models import HOME_BOARD, Board
from app.features.entries import service as entries_service

# Asked for a deleted board's entries: delete them too (otherwise they move home).
DELETE_ENTRIES = "delete"


class HomeBoardError(Exception):
    """Home is the owner's own collection and always exists."""


def delete_board(db: Session, board: Board, entries: str) -> int:
    """Delete the board; its entries move home or are deleted with it. Returns how many entries
    were moved or deleted."""
    if board.slug == HOME_BOARD:
        raise HomeBoardError("Home can't be deleted")
    if entries == DELETE_ENTRIES:
        count = entries_service.delete_board_entries(db, board.slug)
    else:
        count = entries_service.move_board_entries(db, board.slug, HOME_BOARD)
    assistants_service.forget_board(db, board.slug)
    db.delete(board)
    db.commit()
    return count
