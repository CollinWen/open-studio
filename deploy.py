"""
Deploy: reads every setting from deploy.toml and ships the site.

  python deploy.py            backend, then frontend, then the sandbox image
  python deploy.py backend    Fly.io only: snapshots the database, sends settings as Fly secrets, deploys
  python deploy.py frontend   Firebase only: builds with the API address, then deploys
  python deploy.py sandbox    the sandbox image only: builds sandbox/ on Fly and pushes it as the
                              sandbox app's :latest, which the launcher starts every run from
  python deploy.py secrets    Fly secrets only: sends the settings now (restarts a running backend)

Run by hand, or by .github/workflows/deploy.yml on every push to main.
The site is built with its version (the git tag, e.g. v0.1.4) for the footer;
a hand deploy between tags reads like v0.1.4-2-gabc1234.
The backend's settings are listed in backend/app/config.py; the setup steps
are in backend/README.md and frontend/README.md.
"""

import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIRED_SECTIONS = ("site", "fly", "firebase", "r2", "secrets")


def main() -> None:
    # utf-8-sig drops a byte-order mark at the start, which some Windows tools (PowerShell, Notepad)
    # put there and the TOML reader rejects as "Invalid statement (at line 1, column 1)".
    config = tomllib.loads((ROOT / "deploy.toml").read_text(encoding="utf-8-sig"))
    missing = [section for section in REQUIRED_SECTIONS if section not in config]
    if missing:
        sys.exit(f"deploy.toml is missing [{'], ['.join(missing)}] (compare with deploy.toml.example).")
    target = sys.argv[1] if len(sys.argv) > 1 else "all"
    if target == "secrets":
        send_fly_secrets(config, stage=False)
    if target in ("backend", "all"):
        deploy_backend(config)
    if target in ("frontend", "all"):
        deploy_frontend(config)
    # Last, so a failed image push never holds back the site itself.
    if target in ("sandbox", "all"):
        push_sandbox_image(config)


def deploy_backend(config: dict) -> None:
    app = config["fly"]["app"]
    snapshot_database(app)
    # Staged secrets take effect with the deploy, so the backend restarts only once.
    send_fly_secrets(config, stage=True)
    run(["flyctl", "deploy", "--app", app, "--ha=false"], cwd="backend")


def snapshot_database(app: str) -> None:
    """Save a copy of the database volume first, in case a migration goes wrong."""
    listing = subprocess.run(
        [find_executable("flyctl"), "volumes", "list", "--app", app, "--json"],
        capture_output=True, text=True, check=True,
    )
    for volume in json.loads(listing.stdout):
        if volume["name"] == "studio_data":
            run(["flyctl", "volumes", "snapshots", "create", volume["id"]], cwd="backend")


def send_fly_secrets(config: dict, stage: bool) -> None:
    domain, r2, secrets = config["site"]["domain"], config["r2"], config["secrets"]
    firebase_project = config["firebase"]["project"]
    # The site is reachable at Firebase's own addresses as well as the custom domain.
    site_addresses = [
        f"https://{domain}",
        f"https://www.{domain}",
        f"https://{firebase_project}.web.app",
        f"https://{firebase_project}.firebaseapp.com",
    ]
    settings = {
        "OWNER_TOKEN": secrets["owner_token"],
        "OPENROUTER_API_KEY": secrets["openrouter_api_key"],
        "FRONTEND_ORIGIN": ",".join(site_addresses),
        "R2_ACCOUNT_ID": r2["account_id"],
        "R2_ACCESS_KEY_ID": r2["access_key_id"],
        "R2_SECRET_ACCESS_KEY": r2["secret_access_key"],
        "R2_BUCKET": r2["bucket"],
        "MEDIA_PUBLIC_URL": f"https://media.{domain}",
        # Written into each run's kit, so assistants know where to connect.
        "PUBLIC_API_URL": f"https://api.{domain}",
    }
    # Where assistants' skills are read from; the deployed backend has no copy of skills/.
    resources = config.get("assistants", {}).get("resources") or this_commits_skills()
    if resources:
        settings["ASSISTANT_RESOURCES"] = resources
    else:
        print("Note: no [assistants] resources in deploy.toml, so the deployed studio has no skills to give assistants.")
    # Optional: Composio, which runs the add-on tools assistants call through the studio,
    # with the session policy (which tools, which ask first) every run's session starts from.
    composio = config.get("composio", {})
    if composio.get("api_key"):
        settings["COMPOSIO_API_KEY"] = composio["api_key"]
    if composio.get("user_id"):
        settings["COMPOSIO_USER_ID"] = composio["user_id"]
    if composio.get("policy"):
        settings["COMPOSIO_POLICY"] = composio["policy"]
    # Optional: the GitHub App that signs runs' repository tokens. A secret is one line, so the
    # key's line breaks go in written as \n (integrations/github_app.py turns them back).
    github = config.get("github_app", {})
    if github.get("app_id") and github.get("private_key", "").strip():
        settings["GITHUB_APP_ID"] = str(github["app_id"])
        settings["GITHUB_APP_PRIVATE_KEY"] = github["private_key"].strip().replace("\n", "\\n")
    # Optional: Linq, the studio's phone line, so the owner can text the studio.
    linq = config.get("linq", {})
    for key, setting in (("api_key", "LINQ_API_KEY"), ("phone_number", "LINQ_PHONE_NUMBER"),
                         ("webhook_secret", "LINQ_WEBHOOK_SECRET")):
        if linq.get(key):
            settings[setting] = linq[key]
    # Optional: the launcher, which starts sandboxes on Fly for triggered runs and "start a run"
    # (a Fly machine per run, in its own app holding the harness's model key as a Fly secret).
    sandbox = config.get("sandbox", {})
    if sandbox.get("fly_app") and sandbox.get("fly_api_token"):
        settings["SANDBOX_FLY_APP"] = sandbox["fly_app"]
        settings["FLY_API_TOKEN"] = sandbox["fly_api_token"]
        for key in ("harness", "image", "region", "model", "memory_mb"):
            if sandbox.get(key):
                settings[f"SANDBOX_{key.upper()}"] = sandbox[key]
    # Optional: the key run tokens are signed with. Without it one is made from owner_token.
    if secrets.get("run_token_secret"):
        settings["RUN_TOKEN_SECRET"] = secrets["run_token_secret"]
    # Secrets go in through stdin so they never show up in the command line or shell history.
    secret_lines = "\n".join(f"{key}={value}" for key, value in settings.items())
    command = ["flyctl", "secrets", "import", "--app", config["fly"]["app"]]
    run(command + (["--stage"] if stage else []), cwd="backend", stdin=secret_lines)


def this_commits_skills() -> str:
    """This repo's skills/ at the commit being deployed, when GitHub Actions is deploying it,
    so the studio gives assistants exactly the skills that match it. Empty otherwise."""
    repository, commit = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_SHA")
    return f"github:{repository}@{commit}/skills" if repository and commit else ""


def deploy_frontend(config: dict) -> None:
    api_url = f"https://api.{config['site']['domain']}"
    # Vite bakes VITE_ variables from the environment into the build.
    build_settings = {"VITE_API_URL": api_url, "VITE_STUDIO_VERSION": read_version()}
    run(["npm", "run", "build"], cwd="frontend", env=build_settings)
    run(["firebase", "deploy", "--only", "hosting", "--project", config["firebase"]["project"]], cwd="frontend")


def push_sandbox_image(config: dict) -> None:
    """Build sandbox/ on Fly's builder and push it as the sandbox app's :latest, with the sandbox
    app's own deploy token from [sandbox] (never the backend's). Skipped without a launcher, or
    when [sandbox] image names another image, which the launcher then uses instead."""
    sandbox = config.get("sandbox", {})
    if not (sandbox.get("fly_app") and sandbox.get("fly_api_token")):
        print("No [sandbox] fly_app and fly_api_token: no sandbox image to push.")
        return
    if sandbox.get("image"):
        print(f"[sandbox] image is {sandbox['image']}: the launcher uses that, so :latest isn't pushed.")
        return
    command = ["flyctl", "deploy", "--app", sandbox["fly_app"], "--build-only", "--push", "--remote-only"]
    run(command + ["--image-label", "latest"], cwd="sandbox", env={"FLY_API_TOKEN": sandbox["fly_api_token"]})


def read_version() -> str:
    """The version being deployed: the newest tag, plus how far past it this commit is."""
    described = subprocess.run(
        ["git", "describe", "--tags", "--match", "v*", "--always", "--dirty"],
        cwd=ROOT, capture_output=True, text=True,
    )
    return described.stdout.strip() or "dev"


def run(command: list[str], cwd: str, stdin: str | None = None, env: dict | None = None) -> None:
    print(f"> {' '.join(command)}")
    subprocess.run(
        [find_executable(command[0]), *command[1:]],
        cwd=ROOT / cwd,
        input=stdin,
        text=True,
        env={**os.environ, **(env or {})},
        check=True,
    )


def find_executable(name: str) -> str:
    executable = shutil.which(name)
    if not executable:
        sys.exit(f"'{name}' isn't installed or isn't on PATH (see the READMEs).")
    return executable


if __name__ == "__main__":
    main()
