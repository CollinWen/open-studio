"""
Launcher: starts a run's sandbox without anyone pasting its kit line. A Fly
machine in the sandbox app (SANDBOX_FLY_APP) runs the sandbox/ image with
the run's token and the studio's address; start-run.sh fetches the run's
setup and starts the harness, which ends the machine when it exits. The
harness's model key is a Fly secret on that app, so the studio never sees it.

Where it was started (or why it couldn't be) is kept on the run
(launched_on). Starting happens in the background so a request or a wake
never waits on Fly (LAUNCH_IN_BACKGROUND=false in tests). Used by
runs/service.py (the owner's "start now") and runs/wakes.py.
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
