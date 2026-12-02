"""
Wakes: the studio starting a run for an agent on its own, when something
the owner set it to wake on happens (Agent.wake_on): a log line addressed
to it (a mention or a reply), or a new entry on one of its boards (with one
of its wake tags, if it has any). The run gets a task saying what woke it,
lasts WAKE_RUN_MINUTES, and its sandbox is started on the launcher.

The guards, so agents can't wake each other without end:
  - never for a paused agent, nor for what an agent did itself
  - at most WAKE_RUNS_PER_DAY woken runs per agent a day, and one live at a time
    (a mention while it's awake waits in its inbox for the next run)
  - each woken run is one hand-off deeper than the run whose line or entry woke
    it; none past WAKE_DEPTH_MAX
  - only when the launcher is set up and PUBLIC_API_URL says where the studio is

Called by agent_log/service.py after a line is written and entries/service.py
after an entry is added; it never stops either from saving.
"""

import logging
from datetime import datetime, timedelta, timezone

from sqlmodel import Session

from app.config import settings
from app.features.agents import service as agents_service
from app.features.agents.models import Agent
from app.features.runs import launcher, service as runs_service
from app.features.runs.schemas import ALL_BOARDS
from app.integrations import fly_machines

log = logging.getLogger(__name__)

WOKEN = "wake:"


def wake_for_line(
    db: Session, mentions: list[str], writer: str, writer_run_id: str | None, line_id: str, board: str | None, text: str
) -> list[str]:
    """Start a run for each agent the line addresses that wakes on mentions; their run ids."""
    task = (
        f'@{writer} wrote to you in the agent log{f" on {board}" if board else ""} (line {line_id}):\n'
        f'"{text}"\n'
        f'Read the thread (read_log reply_to="{line_id}") and your inbox, do what\'s yours to do, and '
        f'answer with write_to_log(reply_to="{line_id}"), even if only to say no.'
    )
    names = [name for name in mentions if name != writer]
    return _wake(db, names, "mention", writer, writer_run_id, [ALL_BOARDS], task)


def wake_for_entry(
    db: Session, board: str, entry_id: str, title: str, tags: list[str], added_by: str, run_id: str | None
) -> list[str]:
    """Start a run for each agent on the entry's board that wakes on new entries (with a matching
    tag, if it names any), except the agent that added it; their run ids."""
    adder = added_by.removeprefix("agent:")
    task = (
        f'A new entry on {board}, added by {added_by}: "{title}" (entry {entry_id}).\n'
        "Read it (get_entry) and do what your manifest says to do with new entries on this board. "
        "If it's nothing for you, finish the run straight away."
    )
    names = [
        agent.name
        for agent in agents_service.list_agents(db)
        if board in agent.boards and _wants_tags(agent.wake_tags, tags)
    ]
    return _wake(db, names, "entry", adder, run_id, [board], task)


def _wants_tags(wake_tags: list[str], tags: list[str]) -> bool:
    return not wake_tags or bool(set(wake_tags) & {tag.lower() for tag in tags})


def _wake(
    db: Session, names: list[str], reason: str, source: str, source_run_id: str | None, boards: list[str], task: str
) -> list[str]:
    if not names or not fly_machines.is_configured() or not settings.public_api_url:
        return []
    source_run = runs_service.get_run(db, source_run_id) if source_run_id else None
    depth = (source_run.depth if source_run else 0) + 1
    if depth > settings.wake_depth_max:
        return []
    started = []
    for name in dict.fromkeys(names):
        agent = agents_service.get_agent(db, name)
        if agent is None or name == source or not _may_wake(db, agent, reason):
            continue
        try:
            run, token = runs_service.issue_run(
                db, agent, boards, None, settings.wake_run_minutes, f"{WOKEN}{reason}", task, depth
            )
        except runs_service.RunNotAllowedError as error:
            log.info("Didn't wake %s: %s", name, error)
            continue
        launcher.launch_run(run.id, token, settings.public_api_url.rstrip("/"))
        started.append(run.id)
    return started


def _may_wake(db: Session, agent: Agent, reason: str) -> bool:
    if not agent.active or reason not in agent.wake_on:
        return False
    if runs_service.has_live_run_started_by(db, agent, WOKEN):
        return False
    a_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
    return runs_service.count_runs_started_since(db, agent, WOKEN, a_day_ago) < settings.wake_runs_per_day
