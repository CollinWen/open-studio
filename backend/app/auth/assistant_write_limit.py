"""
Assistant write limits: how many entries each assistant may add or edit per hour
(ASSISTANT_WRITES_PER_HOUR), so a runaway assistant can't flood the studio or the
OpenRouter bill, how many comments and plans it may write per hour
(ASSISTANT_NOTES_PER_HOUR), which cost nothing but could still drown the owner,
and how many add-on tools it may call per hour (ASSISTANT_ADDON_CALLS_PER_HOUR),
each of which may cost a paid call on one of the owner's accounts.

Counts are kept in memory, which is right while the backend runs on one
machine; with several machines this would move to a shared store.
Used by auth/viewer.py, comments/service.py, runs/run_notes.py and addons/relay.py.
"""

import time
from collections import defaultdict, deque
from threading import Lock

from app.config import settings

WINDOW_SECONDS = 3600

_recent: dict[tuple[str, str], deque[float]] = defaultdict(deque)
_lock = Lock()


def record_assistant_write(assistant_name: str) -> bool:
    """Count one entry write for this assistant. False (and nothing counted) when it is over its limit."""
    return _record(("entry", assistant_name), settings.assistant_writes_per_hour)


def record_assistant_note(assistant_name: str) -> bool:
    """Count one comment or plan for this assistant. False (and nothing counted) when it is over its limit."""
    return _record(("note", assistant_name), settings.assistant_notes_per_hour)


def record_assistant_addon_call(assistant_name: str) -> bool:
    """Count one add-on tool call for this assistant. False (and nothing counted) when it is over its limit."""
    return _record(("addon", assistant_name), settings.assistant_addon_calls_per_hour)


def forget_assistant_writes() -> None:
    """Start every assistant's counts from zero (used by tests)."""
    with _lock:
        _recent.clear()


def _record(key: tuple[str, str], limit: int) -> bool:
    now = time.monotonic()
    with _lock:
        recent = _recent[key]
        while recent and recent[0] <= now - WINDOW_SECONDS:
            recent.popleft()
        if len(recent) >= limit:
            return False
        recent.append(now)
        return True
