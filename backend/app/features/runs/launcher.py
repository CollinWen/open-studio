"""
Launcher: starts a run's sandbox without anyone pasting its kit line, and
stops it when the run is done or has run out. A Fly
machine in the sandbox app (SANDBOX_FLY_APP) runs the sandbox/ image with
the run's token and the studio's address; start-run.sh fetches the run's
setup and starts the harness, which ends the machine when it exits. The
harness's model key is a Fly secret on that app, so the studio never sees it.

Where it was started (or why it couldn't be) is kept on the run
(launched_on: "fly:<id>", then "stopped fly:<id>"). Starting and stopping
happen in the background so a request or a trigger never waits on Fly
(LAUNCH_IN_BACKGROUND=false in tests). Used by runs/service.py (the owner's
"start now", finishing a run), runs/trigger_firing.py and runs/run_clock.py.
"""

import logging
from concurrent.futures import ThreadPoolExecutor

from sqlmodel import Session

from app.config import settings
from app.database import engine
from app.features.runs.models import Run
from app.integrations import fly_machines

log = logging.getLogger(__name__)

_worker = ThreadPoolExecutor(max_workers=2, thread_name_prefix="launcher")
NOT_SET_UP = "failed: no launcher set up (FLY_API_TOKEN and SANDBOX_FLY_APP)"


def launch_run(run_id: str, token: str, api_url: str) -> None:
    """Start this run's sandbox on Fly, now or in the background."""
    if not fly_machines.is_configured():
        _record(run_id, NOT_SET_UP)
        return
    if settings.launch_in_background:
        _worker.submit(_launch, run_id, token, api_url)
    else:
        _launch(run_id, token, api_url)


def note_not_started(run_id: str, reason: str) -> None:
    """Keep on the run why its sandbox was never started, so the owner sees it there."""
    _record(run_id, f"failed: {reason}"[:300])


def stop_sandbox(run_id: str) -> None:
    """Stop the sandbox the studio started for this run, if it's still marked as running. A
    machine that already ended on its own (the harness exited) counts as stopped."""
    with Session(engine) as db:
        run = db.get(Run, run_id)
        machine = run.launched_on.removeprefix("fly:") if run and run.launched_on.startswith("fly:") else ""
    if not machine:
        return
    if settings.launch_in_background:
        _worker.submit(_stop, run_id, machine)
    else:
        _stop(run_id, machine)


def sandbox_page(run: Run, going: bool) -> str:
    """Where to see this run's sandbox and its logs on Fly: its machine's own page while it's
    going, then the sandbox app's (a machine is destroyed when it ends, but Fly keeps its logs
    there for a few days). Empty when the studio didn't start one."""
    _, started, machine = run.launched_on.partition("fly:")
    if not started or run.launched_on.startswith("failed") or not settings.sandbox_fly_app:
        return ""
    return fly_machines.dashboard_url(settings.sandbox_fly_app, machine if going else "")


def _stop(run_id: str, machine: str) -> None:
    try:
        fly_machines.destroy_machine(settings.sandbox_fly_app, machine)
        _record(run_id, f"stopped fly:{machine}")
    except fly_machines.FlyMachinesError as error:
        log.warning("Couldn't stop the sandbox for run %s: %s", run_id, error)


def _launch(run_id: str, token: str, api_url: str) -> None:
    env = {"OPEN_STUDIO_TOKEN": token, "OPEN_STUDIO_URL": api_url, "OPEN_STUDIO_HARNESS": settings.sandbox_harness}
    image = settings.sandbox_image or f"registry.fly.io/{settings.sandbox_fly_app}:latest"
    try:
        machine = fly_machines.start_machine(
            settings.sandbox_fly_app, image, env, f"run-{run_id}", settings.sandbox_memory_mb, settings.sandbox_region
        )
        _record(run_id, f"fly:{machine}")
    except fly_machines.FlyMachinesError as error:
        log.warning("Couldn't start the sandbox for run %s: %s", run_id, error)
        _record(run_id, f"failed: {error}"[:300])


def _record(run_id: str, launched_on: str) -> None:
    with Session(engine) as db:
        run = db.get(Run, run_id)
        if run is not None:
            run.launched_on = launched_on
            db.add(run)
            db.commit()
