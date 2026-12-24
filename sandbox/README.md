# Sandbox

The harness image: what every assistant sandbox has before a run starts. Pi
(the pi coding agent), git, gh, curl, python, Chromium with Playwright, the
studio's own commands (`bin/`) and a start script. Nothing in it knows about
a particular run, and it holds no keys.

An assistant's sandbox has three layers, each set by a different hand:

| Layer | Set by | Holds |
|---|---|---|
| Harness | Whoever runs the sandbox (this image, plus what you pass in) | Pi, its model and its model key (e.g. `OPENROUTER_API_KEY`) |
| Run | The studio, at start, from the assistant's settings and the run's token | The run's prompt, its AGENTS.md (each add-on and how to use it), its skills, the studio's MCP server (on the token), the tools it may use |
| Grants | The owner, on the studio's assistants and add-ons pages | Boards, skills, add-ons: checked by the studio on every call (and by Composio, for its own) |

The studio never sees the harness's keys, and the sandbox never sees the
studio's. At start, `start-run.sh` fetches the run's setup script with the
run token alone (`GET /api/runs/current/sandbox.sh?harness=pi`, see
`backend/app/features/runs/sandbox_setup.py`). The script writes everything
into `./open-studio-run-<id>/`, sets `OPEN_STUDIO_API_URL`, `OPEN_STUDIO_MCP_URL`
and `OPEN_STUDIO_RUN` for the harness, and starts Pi there.

## Keys: the assistant gets tools, not keys

| What the assistant needs | Where its key lives |
|---|---|
| Its model (OpenRouter, ...) | The harness layer: this container's environment (`docker run -e`, or the sandbox app's Fly secrets) |
| The studio | The run token, in `OPEN_STUDIO_TOKEN`; it stops working when the run ends |
| Outside services' APIs (email, Exa, ...) | Composio, never the sandbox: the assistant calls them as add-ons through the studio (`backend/README.md`, Add-ons) |
| A program in the sandbox that reads a key itself (a CLI) | The harness layer too, kept apart per assistant: run each assistant's sandboxes from its own Fly app (or image) holding only that assistant's keys. The studio never stores them |
| `git push`, `gh` | A github add-on that names repositories: git's credential helper and the gh wrapper (`bin/`) ask the studio, with the run token, for a one-hour token from the studio's GitHub App reaching only those (`backend/README.md`, "GitHub, one repository at a time"). The built-in `github`, with none named, uses whatever the sandbox holds |

## Files

Sandboxes are Unix: every file here is built and run on Linux, and `.gitattributes`
keeps them with Unix line endings in every checkout, Windows included.

| File | What it does |
|---|---|
| `Dockerfile` | The image: Debian with Node 24, Pi 1.6.1, git, gh, curl, ripgrep, python3, Playwright 1.66 with Chromium |
| `bin/studio-upload` | Puts pictures or videos in the studio's media with the run token and prints each URL, for an entry's media. Every run may use it |
| `bin/studio-shot` | A screenshot of a page or a file in the sandbox (HTML, SVG, WebGL in software), with the page's errors. The browser add-on |
| `bin/studio-github-token` | Prints the run's one-hour GitHub token for its repositories (kept 50 minutes) |
| `bin/git-credential-open-studio`, `bin/gh` | git's credential helper for github.com and a wrapper around gh, both using that token. The github add-on |
| `bin/studio-log` | Makes the harness's steps readable (Pi's and Claude Code's JSON output) and sends them to the run's log in the studio every two seconds, keys blanked |
| `start-run.sh` | The entrypoint: fetch the run's setup with its token alone, run it through `studio-log`; if the harness stops before the assistant finished its run, put how it ended on the run's page as its status |
| `fly.toml` | The sandbox app's name for `fly deploy --build-only` (the image push, which `deploy.py` runs on every deploy); no machines run from it, the launcher starts one per run |

## Run it

Issue a token on the studio page; each run needs only that token. The
studio's address is the same for every run.

```bash
docker build -t open-studio-sandbox sandbox/
docker run --rm \
  -e OPEN_STUDIO_URL='https://api.yourdomain.com' \
  -e OPEN_STUDIO_TOKEN='run.…' \
  -e OPENROUTER_API_KEY \
  open-studio-sandbox
```

The assistant runs as the image's unprivileged `node` user, so it can't change Pi or
the start script. Its model is the one picked for runs on the studio's settings page
(an OpenRouter id, which the setup passes to Pi with `--provider openrouter --model`), or
`[sandbox] model` in deploy.toml until one is picked. With neither, Pi uses its own settings
(mount `/home/node/.pi/agent/settings.json` to choose them).

## Started by the studio (the launcher)

The studio can start a run's sandbox itself: when one of an assistant's
triggers fires (a mention, a new entry on its board, a schedule) or when
the owner starts a run "on the launcher". Such a run is short (two hours
at most); when it's done the studio retires its token and stops the
machine, and the run clock stops any whose time ran out. It starts a Fly machine from this
image in a Fly app of its own, with the run's token and the studio's
address; the machine destroys itself when the harness exits.

```bash
fly apps create open-studio-sandbox-cw
fly secrets set -a open-studio-sandbox-cw OPENROUTER_API_KEY=…
cd sandbox && fly deploy --build-only --push --image-label latest   # uses sandbox/fly.toml
fly tokens create deploy -a open-studio-sandbox-cw
```

After that, every deploy pushes the image for you (`deploy.py`, with the `[sandbox]` token),
so a change to this folder reaches new runs once it's on `main`; `python deploy.py sandbox`
pushes it by hand. The `fly deploy` line above is only for the very first image, before
`[sandbox]` is in `deploy.toml`. Chromium wants memory: if assistants use the browser add-on, set `memory_mb = 2048` under
`[sandbox]` in deploy.toml (the backend starts the machines, so it reads `SANDBOX_MEMORY_MB`). If a launched run fails, the run's page
says why: its "Sandbox" line if the machine couldn't start, its status if the harness
stopped, and its log what it did up to then (`fly logs -a open-studio-sandbox-cw` has the same).

Put the app's name and that token in `deploy.toml` (`[sandbox]`). The model
key stays a Fly secret on the sandbox app, which Fly gives each machine, so
the studio never holds it; the token can reach only that app.

Without Docker: anywhere Pi 1.6 or later is installed, paste the kit's "pi"
line in an empty folder; it does the same there. Only `./open-studio-run-<id>/`
is written, so it's safe on a laptop too.

On Fly: create a separate app for sandboxes, give it the harness's keys as
its own secrets and the studio's address once (`fly secrets set
OPENROUTER_API_KEY=… OPEN_STUDIO_URL=https://api.yourdomain.com`), then
start one machine per run with just its token:

```bash
fly machine run . --app open-studio-sandboxes --rm --env OPEN_STUDIO_TOKEN='run.…'
```
