"""
Sandbox script: a sandbox setup written out as one POSIX shell script, the
one the kit's line pipes into sh. It checks the sandbox has the run's token
and the harness's program, makes the run's folder where it is run, writes
every file into it (base64, so no file's content is ever read as shell),
fetches the run's pictures from where they live,
sets the studio's addresses for the harness, and starts it there. Nothing
outside that folder is touched, so it is safe on a laptop too. A refusal
is a script as well, one that says why and stops.

Used by runs/routes.py (GET /api/runs/current/sandbox.sh and /{id}/sandbox.sh).
sandbox/start-run.sh reads the run's id from the first comment ("sets up run <id>"),
to report on the run if the harness stops with an error: keep that line's shape.
"""

import shlex

from app.features.runs.schemas import SandboxSetup

HARNESS_TITLES = {"pi": "Pi", "claude_code": "Claude Code"}
ENV_HINTS = {"OPEN_STUDIO_TOKEN": "the run's token, from its kit"}


PICTURE_MAX_BYTES = 20_000_000
# Best effort: a picture that can't be fetched, or isn't one, is left out and the run still starts.
_FETCH_PICTURE = (
    'picture() { mkdir -p "$(dirname "$1")"; '
    f"kind=$(curl -fsSL --proto '=http,https' --max-time 20 --max-filesize {PICTURE_MAX_BYTES} "
    """-o "$1" -w '%{content_type}' "$2" 2>/dev/null) || kind=; """
    'case "$kind" in image/jpeg*|image/png*|image/webp*|image/gif*) ;; *) rm -f "$1" ;; esac; }'
)


def write_sandbox_script(setup: SandboxSetup) -> str:
    title = HARNESS_TITLES[setup.harness]
    folder = shlex.quote(setup.folder)
    lines = [
        "#!/bin/sh",
        f"# Open Studio: sets up run {setup.run_id} for {title} in ./{setup.folder}, then starts it.",
        f"# Skills: {', '.join(setup.skills) or 'none'}.",
        f"# The harness ({setup.program}) and its own model key come from this machine, not the studio.",
        "set -eu",
        *(f': "${{{name}:?set {name} first: {ENV_HINTS.get(name, "see the kit")}}}"' for name in setup.env),
        f"command -v {setup.program} >/dev/null 2>&1 || {{ echo 'open-studio: {setup.program} is not installed here' >&2; exit 1; }}",
        f"mkdir -p {folder}",
        f"cd {folder}",
        "put() { mkdir -p \"$(dirname \"$1\")\"; printf '%s' \"$2\" | base64 -d > \"$1\"; }",
        *(f"put {shlex.quote(file.path)} '{file.content_base64}'" for file in setup.files),
        *([_FETCH_PICTURE] if setup.pictures else []),
        *(f"picture {shlex.quote(one.path)} {shlex.quote(one.url)}" for one in setup.pictures),
        "export " + " ".join(f"{name}={shlex.quote(value)}" for name, value in setup.exports.items()),
        f"echo 'open-studio: run {setup.run_id} is set up in ./{setup.folder}; starting {title}' >&2",
        setup.command,
    ]
    return "\n".join(lines) + "\n"


def write_refusal_script(reason: str) -> str:
    """A script that only says why the sandbox can't be set up, and fails."""
    return f"#!/bin/sh\necho {shlex.quote(f'open-studio: {reason}')} >&2\nexit 1\n"
