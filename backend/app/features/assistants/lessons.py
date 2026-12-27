"""
Lessons: what an assistant has learned about how to work here, saved by the
assistant itself for its own later runs. Each is one instruction with what it
rests on, kept on the assistant and written into every run's prompt
(runs/run_kit.py). When to save one, and what never to, is
skills/self-learning/.

A lesson grants nothing: boards, add-ons and the lead grant are checked
elsewhere, whatever a lesson says. The list is kept short on purpose, so a full
one refuses more until the assistant replaces or forgets one. Every change is
noted on the run that made it, and the owner can remove any lesson.
Used by assistants/routes.py (the owner) and assistant_server/lesson_tools.py.
"""

import threading
import uuid
from datetime import datetime, timezone

from sqlmodel import Session

from app.auth.viewer import Viewer
from app.features.assistants.models import Assistant
from app.features.assistants.schemas import LessonOut
from app.features.runs import run_notes

LESSONS_MAX = 15
LESSON_MAX_LENGTH = 400

# The list is read, changed and written back; two runs at once would each lose the other's lesson.
_LISTS = threading.Lock()


class LessonNotAllowedError(Exception):
    """The lesson can't be saved or forgotten; the message says why."""


def save_lesson(db: Session, viewer: Viewer, lesson: str, because: str, replaces: str = "") -> list[LessonOut]:
    """Add a lesson to the assistant whose run this is, or put it in the place of one it has."""
    lesson, because = _one_line(lesson, "lesson"), _one_line(because, "because")
    with _LISTS:
        assistant = _own_assistant(db, viewer)
        kept = list(assistant.lessons)
        new = {
            "id": uuid.uuid4().hex[:6],
            "text": lesson,
            "because": because,
            "run_id": viewer.run_id,
            "saved_at": datetime.now(timezone.utc).isoformat(),
        }
        if replaces:
            kept[_place_of(kept, replaces)] = new
        elif len(kept) >= LESSONS_MAX:
            raise LessonNotAllowedError(
                f"You have {LESSONS_MAX} lessons, the most there's room for: replace one (replaces) or forget one first"
            )
        else:
            kept.append(new)
        _keep(db, assistant, kept)
    said = "Replaced a lesson" if replaces else "Saved a lesson"
    run_notes.note_change(db, viewer.run_id, viewer.assistant_name, f"{said}: {lesson} Because: {because}")
    return list_lessons(assistant)


def forget_own_lesson(db: Session, viewer: Viewer, lesson_id: str, because: str) -> list[LessonOut]:
    """The assistant dropping one of its own lessons, saying why."""
    because = _one_line(because, "because")
    with _LISTS:
        assistant = _own_assistant(db, viewer)
        forgotten = _take_out(db, assistant, lesson_id)
    run_notes.note_change(db, viewer.run_id, viewer.assistant_name, f"Forgot a lesson: {forgotten['text']} Because: {because}")
    return list_lessons(assistant)


def remove_lesson(db: Session, assistant: Assistant, lesson_id: str) -> None:
    """The owner removing a lesson."""
    with _LISTS:
        db.refresh(assistant)
        _take_out(db, assistant, lesson_id)


def list_lessons(assistant: Assistant) -> list[LessonOut]:
    """Its lessons, in the order it saved them."""
    return [LessonOut(**lesson) for lesson in assistant.lessons]


def _own_assistant(db: Session, viewer: Viewer) -> Assistant:
    assistant = db.get(Assistant, viewer.assistant_name) if viewer.is_run else None
    if assistant is None:
        raise LessonNotAllowedError("Only an assistant on a run keeps lessons")
    return assistant


def _place_of(lessons: list[dict], lesson_id: str) -> int:
    for place, lesson in enumerate(lessons):
        if lesson["id"] == lesson_id:
            return place
    raise LessonNotAllowedError(f"No lesson {lesson_id}")


def _take_out(db: Session, assistant: Assistant, lesson_id: str) -> dict:
    kept = list(assistant.lessons)
    taken = kept.pop(_place_of(kept, lesson_id))
    _keep(db, assistant, kept)
    return taken


def _keep(db: Session, assistant: Assistant, lessons: list[dict]) -> None:
    assistant.lessons = lessons
    db.add(assistant)
    db.commit()
    db.refresh(assistant)


def _one_line(text: str, field: str) -> str:
    """One line, so a lesson can't pass for another part of the prompt it's written into."""
    line = " ".join(text.split())
    if not line:
        raise LessonNotAllowedError(f"Say something in {field}")
    if len(line) > LESSON_MAX_LENGTH:
        raise LessonNotAllowedError(f"{field} is {len(line)} characters; keep it under {LESSON_MAX_LENGTH}")
    return line
