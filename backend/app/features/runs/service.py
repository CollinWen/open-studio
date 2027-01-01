"""
Run service: issuing a token, which starts a run (one session of one assistant,
with a token that says what it may do), describing one, setting up a sandbox
for it, noting where its harness keeps the session, and finishing it.

The rules for what a run may be given:
  - only the owner issues tokens, by hand or through a trigger the owner set
    (trigger_firing.py); a run token can't start runs itself
  - the assistant must be active and signed on to each of the run's boards (or
    the run reaches all its boards, "*")
  - its add-ons must be its assistant's (all of them, unless the owner picks fewer)
  - each add-on must work in the harness it runs in (addon_check.py): checked when the
    studio starts its sandbox, and when a sandbox started by hand asks for its setup
  - its token works for RUN_MINUTES (or as asked, up to RUN_MINUTES_MAX)
  - its session link may only go to a site in SESSION_LINK_SITES, and only
    while the run is live; a link that browsers could read as another site
    (a "\", a "name@" before the host) is refused

Used by runs/routes.py and assistant_server/run_tools.py. The token itself is
made in auth/run_tokens.py; the kit's prompt and lines in run_kit.py; the
sandbox's files and start command in sandbox_setup.py, its AGENTS.md in
assistants/agents_md.py; starting and stopping its sandbox on Fly in launcher.py.

A run goes starting (issued, nothing heard yet) → working (its assistant has
called in; live_runs.py) → done (finished: token retired, sandbox stopped),
or expired if its time ran out first. Its status is the assistant's one line on
what it's doing now.
"""

import threading
from datetime import datetime, timedelta, timezone
import re
from urllib.parse import urlsplit

from sqlmodel import Session, select

from app.auth.run_tokens import RunClaims, make_run_token
from app.auth.viewer import Viewer
from app.config import settings
from app.features.addons import service as addons_service
from app.features.assistants import lead_rules
from app.features.assistants import service as assistants_service
from app.features.assistants.agents_md import write_agents_md
from app.features.assistants.models import Assistant
from app.features.assistants.skill_choice import choose_again_if_stale
from app.features.boards import service as boards_service
from app.features.comments import service as comments_service
from app.features.entries import service as entries_service
from app.features.model_settings.current_models import model_for
from app.features.runs import launcher, run_log, run_notes
from app.features.runs.board_overview import describe_boards
from app.features.runs.addon_check import explain_addons_that_cannot_work
from app.features.runs.models import Run
from app.features.runs.run_pictures import describe_pictures, pick_pictures
from app.features.runs.run_kit import build_kit, build_prompt, run_addon_names, run_skill_names
from app.features.runs.sandbox_setup import build_sandbox_setup
from app.features.runs.schemas import ALL_BOARDS, RunCreate, RunKit, RunOut, SandboxSetup
from app.features.runs.task_context import describe_task_context

LIST_LIMIT = 100
SUMMARY_MAX_LENGTH = 4000
STATUS_MAX_LENGTH = 200
# A session link's host: letters, digits, dots and hyphens, which browsers and Python read alike.
_PLAIN_HOST = re.compile(r"[a-z0-9.-]+")

# Held while a run's limits are checked and it's issued (a trigger, a lead starting one), so two
# starts at once can't both pass "one live run" or a day's limit. The backend is one process.
RUN_STARTS = threading.Lock()


class RunNotAllowedError(Exception):
    """The run asks for something its starter or its assistant may not have."""


class AddonsCannotWorkError(RunNotAllowedError):
    """One of the run's add-ons has nothing that works in its harness."""


class SessionSiteNotAllowedError(RunNotAllowedError):
    """A session link goes to a site not in SESSION_LINK_SITES."""


def start_run(db: Session, data: RunCreate, starter: Viewer, api_url: str) -> tuple[Run, str]:
    """The new run and its token (shown once, in the kit). With `launch`, its sandbox is
    started on the launcher too."""
    if not starter.is_owner:
        raise RunNotAllowedError("Only the owner issues tokens")
    assistant = assistants_service.get_assistant(db, data.assistant)
    if assistant is None or not assistant.active:
        raise RunNotAllowedError(f"No active assistant {data.assistant}")
    # A run the studio starts has nothing watching it but its token's end, so it's always short.
    minutes = data.minutes or (settings.trigger_run_minutes if data.launch else settings.run_minutes)
    if data.launch and minutes > settings.launched_run_minutes_max:
        raise RunNotAllowedError(f"A run the studio starts lasts at most {settings.launched_run_minutes_max} minutes")
    run, token = issue_run(
        db, assistant, data.boards, data.addons, minutes, starter.added_by, data.task,
        harness=settings.sandbox_harness if data.launch else None,
    )
    if data.launch:
        launcher.launch_run(run.id, token, _public(api_url))
        db.refresh(run)
    return run, token


def issue_run(
    db: Session,
    assistant: Assistant,
    boards: list[str],
    addons: list[str] | None,
    minutes: int,
    started_by: str,
    task: str = "",
    depth: int = 0,
    harness: str | None = None,
    about_entry_id: str = "",
) -> tuple[Run, str]:
    """A run for an active assistant, checked against what it has: the owner's start_run, or a
    trigger (trigger_firing.py) acting for the owner. Returns it with its token. With the
    harness it will start in, its add-ons must all work there."""
    assistant_viewer = Viewer(role="assistant", assistant_name=assistant.name)
    boards = _checked_boards(db, assistant_viewer, boards)
    addons = _checked_addons(db, assistant, addons)
    if harness:
        _check_addons_work(db, addons, harness)
    if minutes > settings.run_minutes_max:
        raise RunNotAllowedError(f"A token can last at most {settings.run_minutes_max // (24 * 60)} days")
    if not settings.run_token_secret:
        raise RunNotAllowedError("Set RUN_TOKEN_SECRET (or OWNER_TOKEN) to start runs")

    run = Run(
        assistant=assistant.name,
        assistant_id=assistant.id,
        boards=boards,
        addons=addons,
        started_by=started_by,
        task=task.strip(),
        about_entry_id=about_entry_id,
        depth=depth,
        lead=assistant.lead,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=minutes),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    # This run works with the choice as it is; a stale one is chosen again for the next.
    choose_again_if_stale(db, assistant)
    claims = RunClaims(run_id=run.id, assistant=run.assistant, scopes=frozenset(scopes_of(run)), expires_at=_aware(run.expires_at))
    return run, make_run_token(claims)


def make_kit(db: Session, run: Run, token: str, api_url: str) -> RunKit:
    """The kit for a run just started: its token, where to connect, its prompt, and the
    line that sets up a sandbox for it."""
    assistant = _assistant_of(db, run)
    return build_kit(
        describe_run(db, run), run, token, _public(api_url), _sandbox_services(db, run, assistant),
        _write_prompt(db, run, assistant, _public(api_url)),
    )


def make_sandbox_setup(db: Session, run: Run, harness: str, api_url: str) -> SandboxSetup:
    """What a fresh sandbox writes and runs to start this run in this harness: its prompt,
    skills, AGENTS.md and studio connection. Only while the run is live. Raises
    skills_service.UnknownSkillsError if one of its skills has gone."""
    if not is_live(run):
        raise RunNotAllowedError(f"This run has {'finished' if run.finished_at else 'run out'}")
    assistant = _assistant_of(db, run)
    api_url = _public(api_url)
    skills = run_skill_names(assistant)
    names = run_addon_names(run, assistant)
    _check_addons_work(db, names, harness)
    addons = [addons_service.describe_addon(addon) for addon in addons_service.find_addons(db, names)]
    reach = _reach(db, run, assistant)
    its_boards = assistants_service.assistant_boards(db, assistant)
    agents_md = write_agents_md(
        run.assistant, assistant.id, assistant.description, run.boards, addons, assistant.addon_instructions, skills,
        assistants_service.teammates_of(db, assistant, reach),
        lead_rules.summarize_lead(db, assistant, its_boards) if run.lead else None, lead_rules.lead_name(db, assistant),
    )
    pictures = pick_pictures(db, run, reach)
    prompt = _write_prompt(db, run, assistant, api_url, describe_pictures(pictures))
    return build_sandbox_setup(
        run, harness, prompt, skills, api_url, agents_md, _sandbox_services(db, run, assistant), model_for("runs"),
        pictures,
    )


def _write_prompt(db: Session, run: Run, assistant: Assistant, api_url: str, pictures: str = "") -> str:
    """The run's prompt as things stand now: its boards' overview and what its task is about. Only a
    sandbox has the pictures in its folder, so only its prompt names them."""
    overview = describe_boards(db, run, _reach(db, run, assistant))
    return build_prompt(run, assistant, api_url, overview, describe_task_context(db, run), pictures)


def _reach(db: Session, run: Run, assistant: Assistant) -> list[str]:
    """The boards a run may work on, by name."""
    return assistants_service.assistant_boards(db, assistant) if run.boards == [ALL_BOARDS] else run.boards


def preview_agents_md(db: Session, assistant: Assistant) -> str:
    """The AGENTS.md a run of this assistant would get, on all its boards and with all its add-ons."""
    addons = [addons_service.describe_addon(addon) for addon in addons_service.find_addons(db, assistant.addons)]
    boards = assistants_service.assistant_boards(db, assistant)
    return write_agents_md(
        assistant.name, assistant.id, assistant.description, boards, addons, assistant.addon_instructions,
        run_skill_names(assistant), assistants_service.teammates_of(db, assistant, boards),
        lead_rules.summarize_lead(db, assistant, boards), lead_rules.lead_name(db, assistant),
    )


def scopes_of(run: Run) -> list[str]:
    """What the run's token allows, as written in it: "board:<slug>" (or "board:*"),
    "addon:<name>" for each of its add-ons, and "lead" for a lead's run."""
    lead = [lead_rules.LEAD_SCOPE] if run.lead else []
    return sorted([*(f"board:{board}" for board in run.boards), *(f"addon:{name}" for name in run.addons), *lead])


def get_run(db: Session, run_id: str) -> Run | None:
    return db.get(Run, run_id)


def is_live(run: Run) -> bool:
    """Its token still works: starting or working."""
    return _state(run) in ("starting", "working")


def count_runs_started_since(db: Session, assistant: Assistant, started_by_prefix: str, since: datetime) -> int:
    """How many of this assistant's runs were started this way since then (the triggers' daily cap).
    Runs whose sandbox never started did no work, so they don't use up the day."""
    query = select(Run).where(Run.assistant_id == assistant.id, Run.created_at >= since)
    runs = [run for run in db.exec(query) if run.started_by.startswith(started_by_prefix)]
    return sum(1 for run in runs if not run.launched_on.startswith("failed"))


def list_live_runs(db: Session, assistant: str) -> list[Run]:
    """This assistant's runs whose tokens still work, newest first."""
    query = select(Run).where(Run.assistant == assistant, Run.finished_at.is_(None)).order_by(Run.created_at.desc())
    return [run for run in db.exec(query) if is_live(run)]


def has_live_run_started_by(db: Session, assistant: Assistant, started_by_prefix: str) -> bool:
    query = select(Run).where(Run.assistant_id == assistant.id, Run.finished_at.is_(None))
    return any(run.started_by.startswith(started_by_prefix) and is_live(run) for run in db.exec(query))


def can_see_run(viewer: Viewer, run: Run) -> bool:
    """The owner, or the assistant on this run's own token."""
    return viewer.is_owner or (viewer.is_assistant and viewer.run_id == run.id)


def list_runs(db: Session, assistant: str | None = None, before: datetime | None = None) -> list[RunOut]:
    """Newest first, LIST_LIMIT at most; `before` (the oldest one already shown) gives the next ones."""
    query = select(Run).order_by(Run.created_at.desc()).limit(LIST_LIMIT)
    if assistant:
        query = query.where(Run.assistant == assistant)
    if before:
        query = query.where(Run.created_at < before)
    return describe_runs(db, list(db.exec(query)))


def describe_run(db: Session, run: Run) -> RunOut:
    return describe_runs(db, [run])[0]


def describe_runs(db: Session, runs: list[Run]) -> list[RunOut]:
    """Each run's record with what it did (plans, comments, entries added), counted for all of them
    at once: four queries however many runs there are."""
    ids = [run.id for run in runs]
    plans = run_notes.describe_runs_notes(db, ids)
    comments = comments_service.describe_runs_comments(db, ids)
    added = entries_service.list_entries_added_in_runs(db, ids)
    logged = run_log.last_logged(db, ids)
    return [
        _describe(run, plans.get(run.id), comments.get(run.id), added.get(run.id, []), logged.get(run.id)) for run in runs
    ]


def _describe(
    run: Run,
    plans: run_notes.RunActivity | None,
    comments: comments_service.RunComments | None,
    added: list[tuple[str, datetime]],
    logged_at: datetime | None,
) -> RunOut:
    moments = [run.created_at, run.last_called_at, run.finished_at, plans and plans.last_at, comments and comments.last_at]
    moments += [created_at for _, created_at in added[-1:]]
    return RunOut(
        **run.model_dump(),
        state=_state(run),
        scopes=scopes_of(run),
        added=[entry_id for entry_id, _ in added],
        plans=plans.count if plans else 0,
        comments=comments.count if comments else 0,
        last_active_at=max(_aware(moment) for moment in moments if moment is not None),
        logged_at=logged_at,
        sandbox_page=launcher.sandbox_page(run, going=is_live(run) and not run.status.startswith("sandbox stopped")),
    )


def set_run_session(db: Session, run: Run, url: str) -> Run:
    """Note where the harness keeps this run's session. Only while the run is live,
    and only to an allowed site (SESSION_LINK_SITES)."""
    if not is_live(run):
        raise RunNotAllowedError(f"This run has {'finished' if run.finished_at else 'run out'}")
    if not _is_allowed_session_site(url):
        raise SessionSiteNotAllowedError(f"Session links may only go to: {', '.join(settings.session_link_sites)}")
    run.session_url = url
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def finish_run(db: Session, run: Run, summary: str) -> Run:
    """End the run: it's done, its token stops working, and a sandbox the studio started for
    it is stopped. Finishing twice keeps the first summary."""
    if run.finished_at is None:
        run.finished_at = datetime.now(timezone.utc)
        run.summary = summary.strip()[:SUMMARY_MAX_LENGTH]
        db.add(run)
        db.commit()
        db.refresh(run)
        launcher.stop_sandbox(run.id)
    return run


def set_run_status(db: Session, run: Run, text: str) -> Run:
    """The assistant's one line on what this run is doing now."""
    run.status = text.strip()[:STATUS_MAX_LENGTH]
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def list_runs_to_stop(db: Session) -> list[Run]:
    """Runs that ran out with a sandbox the studio started still marked as running (run_clock.py)."""
    query = select(Run).where(Run.finished_at.is_(None), Run.launched_on.startswith("fly:"))
    return [run for run in db.exec(query) if _state(run) == "expired"]


def _assistant_of(db: Session, run: Run) -> Assistant:
    """The run's assistant: the one it was issued to. A run whose assistant was removed (even if another
    has its name now) has nothing to set up."""
    assistant = assistants_service.get_assistant(db, run.assistant)
    if assistant is None or assistant.id != run.assistant_id:
        raise RunNotAllowedError(f"The assistant this run was issued to ({run.assistant}, {run.assistant_id}) was removed")
    return assistant


def _sandbox_services(db: Session, run: Run, assistant: Assistant) -> list[str]:
    """The sandbox's own tools (web, code, github) its add-ons allow, of those its assistant still has."""
    names = run_addon_names(run, assistant)
    return [addon.service for addon in addons_service.find_addons(db, names) if addon.kind == "sandbox"]


def _checked_addons(db: Session, assistant: Assistant, asked: list[str] | None) -> list[str]:
    """All the assistant's add-ons that are still defined, or the ones asked for, each the assistant's."""
    has = [addon.name for addon in addons_service.find_addons(db, assistant.addons)]
    if asked is None:
        return has
    missing = [name for name in dict.fromkeys(asked) if name not in has]
    if missing:
        raise RunNotAllowedError(f"{assistant.name} doesn't have the add-ons: {', '.join(missing)}")
    return list(dict.fromkeys(asked))


def _check_addons_work(db: Session, names: list[str], harness: str) -> None:
    problem = explain_addons_that_cannot_work(addons_service.find_addons(db, names), harness)
    if problem:
        raise AddonsCannotWorkError(problem)


def _public(api_url: str) -> str:
    """The address assistants reach this API at: PUBLIC_API_URL, or the one the request came in on."""
    return (settings.public_api_url or api_url).rstrip("/")


def _checked_boards(db: Session, assistant_viewer: Viewer, asked: list[str]) -> list[str]:
    """The boards as asked, once each is one the assistant is signed on to; ["*"] stays as it is."""
    if ALL_BOARDS in asked:
        if len(asked) > 1:
            raise RunNotAllowedError('Give either "*" (all its boards) or a list of boards, not both')
        return [ALL_BOARDS]
    boards: list[str] = []
    for slug in dict.fromkeys(asked):
        board = boards_service.get_board(db, slug)
        if board is None or not boards_service.can_add_to_board(assistant_viewer, board):
            raise RunNotAllowedError(f"{assistant_viewer.assistant_name} isn't signed on to board {slug}")
        boards.append(board.slug)
    return boards


def _is_allowed_session_site(url: str) -> bool:
    if not settings.session_link_sites:
        return True
    parts = urlsplit(url)
    # Browsers read "\" as "/" where Python doesn't, so "https://evil.example\@claude.ai" looks
    # like claude.ai here but opens evil.example. A session link needs no "\" and no "name@"
    # before its host, so either is refused, as is a host Python and browsers could read apart.
    if "\\" in url or "@" in parts.netloc:
        return False
    host = (parts.hostname or "").lower()
    if not _PLAIN_HOST.fullmatch(host):
        return False
    return any(host == site or host.endswith(f".{site}") for site in settings.session_link_sites)


def _state(run: Run) -> str:
    if run.finished_at is not None:
        return "done"
    if _aware(run.expires_at) <= datetime.now(timezone.utc):
        return "expired"
    return "working" if run.started_at else "starting"


def _aware(moment: datetime) -> datetime:
    # SQLite gives times back without a zone; they were stored in UTC.
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)
