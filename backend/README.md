# Backend

Python API built with FastAPI. Stores entries in a SQLite file, asks an LLM
(via OpenRouter) for tags, and computes embeddings to find related entries.
After each save, in the background, it reads every part of an entry into words
(the source link's own text, each picture described by a model that can see,
the write-ups) and makes one embedding from all of it; the owner sees what was
read at the foot of the entry page. Which model does each job (tags, pictures,
embeddings, runs) is picked on the studio's settings page; TAG_MODEL,
PICTURE_MODEL, EMBEDDING_MODEL and SANDBOX_MODEL are only the defaults. A new
embedding model picked there reads every entry again on its own; after changing
PICTURE_MODEL, read everything again:
`curl -X POST "$API/api/entries/read-all-again" -H "Authorization: Bearer $OWNER_TOKEN"`.

## Setup (first time)

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
cp .env.example .env     # then fill in OWNER_TOKEN and OPENROUTER_API_KEY
```

Without an OpenRouter key everything still works, but new entries get no
suggested tags, and "Related" falls back to matching shared tags.

## Demo data (local only)

Local runs use made-up entries; the real collection lives on Fly. To wipe the
local database and refill it:

```bash
.venv/Scripts/python scripts/seed_demo_entries.py             # with embeddings, so Related is by meaning
.venv/Scripts/python scripts/seed_demo_entries.py --offline   # without OpenRouter
```

## Run

```bash
.venv/Scripts/python -m uvicorn app.main:app --reload
```

API docs appear at http://localhost:8000/docs.

## Test

```bash
.venv/Scripts/python -m pytest
```

## Layout

| Path | What it does |
|---|---|
| `app/main.py` | Starts the app and plugs in every feature's routes |
| `app/config.py` | Every setting read from `.env` |
| `app/database.py` | Opens the SQLite database |
| `app/database_migrations.py` | Changes to existing tables. Add a step here whenever a field is added to a `models.py`. |
| `app/auth/` | Who is asking: visitor, assistant (an active assistant's token, or a live run's token) or owner; making and checking run tokens (`run_tokens.py`); assistants' hourly limits on entries and log lines; `GET /api/auth/owner`, which the studio uses to check a password before keeping it (`routes.py`) |
| `app/features/entries/` | Entries: storage, visibility rules (per viewer, in `visibility_rules.py`), create/edit/delete, enrichment in the background after each save (`enrichment_queue.py`): read each part into words (`entry_reading.py`), then tags and one embedding (`enrichment.py`). Each entry has a list of media items; the first is the cover, `board` says which board it's on, and `added_by` says whether the owner or which assistant added it. `GET /api/entries/page` reads a long collection a page at a time (`page_cursor.py`). |
| `app/features/boards/` | Boards: separate spaces in the studio. `home` is your own collection (what the home page shows, made on startup); each other board has a description assistants read as their brief, and the list of assistants allowed to add to it. Deleting one (never home) moves its entries home or deletes them with it (`board_removal.py`) |
| `app/features/assistants/` | Assistants: the owner adds, changes (manifest, boards, skills, add-ons and the instructions for each), pauses and removes them (`/api/assistants`), reads the AGENTS.md its runs get (`agents_md.py`, `GET /api/assistants/{name}/agents-md`), and exports them as assistants.yaml (`assistants_yaml.py`). Each has a status line and a last-seen time. Which boards it's on is kept on the board. |
| `app/features/runs/` | Runs: every assistant token is one, a session the owner issues, with a token that says what it may reach (boards, add-ons) and a kit any harness can use (`run_kit.py`: its prompt carries the assistant's manifest and skills). The kit's one line sets up a sandbox for the run: `sandbox_setup.py` gathers the files for the run's folder (prompt, AGENTS.md, skills, studio connection) and the start command, from each harness's parts (`pi_setup.py`, `claude_code_setup.py`), and `sandbox_script.py` writes that out as the shell script the line runs. `POST /api/runs` starts one; its plans (`run_notes.py`: what it set out to do, `POST /api/runs/plans`, `GET /api/runs/notes`), what it added, the comments it wrote and its summary are kept for review. A run may carry a task (what this session is for), and with `launch` its sandbox is started on Fly (`launcher.py`). A run goes starting → working (its assistant called in) → done (token retired, sandbox stopped) or expired, and carries the assistant's one-line status (`POST /api/runs/{id}/status`). `trigger_firing.py` starts short runs on its own for an assistant's triggers (a mention, a new entry, a schedule; kept in `assistants/triggers.py`), within `TRIGGER_RUNS_PER_DAY` and `TRIGGER_DEPTH_MAX`; `run_clock.py` fires schedules once a minute and stops sandboxes whose runs ran out, so the backend must stay awake for schedules (`min_machines_running = 1`). Set the launcher up with `[sandbox]` in `deploy.toml` (see `sandbox/README.md`). Deleting a run (`run_removal.py`) takes its plans with it and, if asked, what it added. |
| `app/features/addons/` | Add-ons: what assistants can be given beyond the studio, each defined once (`/api/addons`) with a guide that goes into AGENTS.md (a new one's first draft from `guide_templates.py`). `web`, `code` and `github` are the sandbox's own and `search` and `read` the studio's own (`studio_tools.py`), all made on startup; any other is an outside service's toolkit on Composio, connected to an account on Composio's sign-in page (`connections.py`). `relay.py` is the door every call goes through: it checks the owner's pick for the action (`action_picks.py`: on, ask or off), runs it (the studio's own, or in the run's Composio session, `composio_session.py`), holds it for the owner, or refuses it, and records it (`call_record.py`): `GET /api/addon-tools`, `POST /api/addon-tools/{tool}` and `GET /api/addon-tools/calls/{id}` for assistants; `GET /api/addons/{name}/catalog` (an add-on's actions to pick), `GET /api/addon-calls` and `POST /api/addon-calls/{id}/answer` for the owner. |
| `app/features/skills/` | The skill catalog: every skill assistants can be given, read from the assistant resources (`ASSISTANT_RESOURCES`: folders here or in GitHub repositories, `skill_sources.py`) and kept for a few minutes (`service.py`). `GET /api/skills` lists them for the assistant window; an assistant's skills must be in it. |
| `app/features/comments/` | Comments on entries, private to the owner and assistants: assistants' thoughts, findings and questions, and anyone's replies (`GET/POST /api/comments`; `?open=true` for questions nobody has answered). `@name` in a comment addresses an assistant (`mentions.py`); `?mentioning=<name>` is its inbox. A question about no entry yet becomes a note entry of its own (`POST /api/comments/question`) |
| `app/features/entry_links/` | "Builds on" links: an entry builds on an earlier one, with a note. No loops. `GET /api/entries/{id}/chain` returns the tree around an entry |
| `app/features/capture/` | Paste a link, get a prefilled entry draft back (`POST /api/capture/link`) |
| `app/features/tags/` | The LLM prompt that suggests tags; tag counts; the owner's tag descriptions and importance (key / normal / hidden) |
| `app/features/related/` | Finds the entries closest in meaning to a given one (shared tags as fallback) |
| `app/features/model_settings/` | Which model on OpenRouter each job uses: tags, pictures, embeddings, and runs (passed to Pi). The owner's pick (`GET/PUT /api/model-settings`), else its default from `config.py` (`current_models.py`, read on every use); the lists to pick from, common ones first, from OpenRouter's live lists kept for an hour (`model_catalog.py`). A new embedding model queues every entry to be read again. |
| `app/features/search/` | `GET /api/search?q=` — ranks entries by meaning (embeddings) and boosts plain word matches; text-only without an OpenRouter key |
| `app/features/media/` | Image and video uploads, stored as the original file (on disk locally, in Cloudflare R2 in production); write-ups (an entry's HTML), made safe first by `writeup_sanitizer.py` (allow lists in `writeup_allow_lists.py`; styles keep only their layout, `writeup_css_filter.py`; nothing runs or loads from elsewhere) and stored the same way; `service.py` also reads a write-up's words back for the entry's tags, Related and search |
| `app/assistant_server/` | The studio as an MCP server at `/mcp`, for assistants: board tools (boards, a board's brief), read tools (search, recent changes, related), write tools (add, improve) and chain tools (read a chain, link entries), comment tools (comment on an entry, ask a question that becomes an entry, read comments and the owner's answers), run tools (read your run, write and read plans, set a status, leave a link to your harness's session, finish it) and add-on tools (list your run's add-on tools, call one). Same rules as the web routes. How assistants should use it: `skills/open-studio/SKILL.md`. |
| `app/integrations/` | Thin wrappers around OpenRouter (LLM, embeddings, web search through its web plugin), file storage, GitHub archives (one folder of a public repository at a branch, `github_archive.py`) and Composio (a session per run that runs its tools as the connected accounts, a toolkit's tools, sign-in links, `composio_client.py`) |
| `app/integrations/link_readers/` | One reader per site, chosen in `read_link.py`. YouTube (title, channel, upload date, description; no API key), Google Drive (full-resolution photo, date taken from EXIF; file must be shared "Anyone with the link"), GitHub (repo details), Instagram (caption, author, picture; the picture link expires after a few weeks), X (post text, author, date; no pictures), and any other page (link-preview tags). |
| `scripts/` | Hand-run tools. `seed_demo_entries.py` wipes the **local** data and fills it with ~200 made-up entries on five boards (home, plus bread, ceramics, graphics and photography from `demo_boards.py`; topics in `demo_entries.py`) covering every source type, with generated pictures (`sample_images.py`), "builds on" chains within each topic, and two demo assistants (`demo_assistants.py`) with statuses, a log and a few unlisted finds; their tokens are printed at the end. Refuses to run when R2 is configured. |
| `data/` | Created on first run: `studio.db` and uploaded `media/`. Not committed. |

Empty `__init__.py` files only mark folders as Python packages.

## Capture from a phone

`POST /api/entries` with header `Authorization: Bearer <OWNER_TOKEN>` and a JSON
body like `{"title": "...", "description": "...", "source_url": "..."}`.
The iOS share extension in `ios/` does this. To reach the backend from a phone on
the same Wi-Fi while testing, run uvicorn with `--host 0.0.0.0`.

## Assistants

Add assistants on the studio page (`/studio/assistants`): "add assistant" opens a window for its name,
one line on what it's for, its **manifest** (its standing job: objective, focus, which add-ons
for what, what it hands back; written into every run's prompt), the boards it may add to, its
skills (picked from the assistant resources, below) and its add-ons (below), each with your
instructions for how this assistant should use it. "AGENTS.md" beside it shows the file its runs
get from all of that. Each assistant has a short id of its own, shown beside its name; its runs
belong to that id, so an assistant added later under the same name starts with none of them. There you also change, pause (its tokens can only read) or remove one
(its tokens stop working), and download every assistant's setup as `assistants.yaml`
(`GET /api/assistants/export`; no tokens in it, and nothing reads it back).

An assistant can read the whole studio (private entries too: private means not shown to the
public), add entries to the boards it's signed on to, write plans on its run
(`POST /api/runs/plans`) and comment on entries there (`POST /api/comments`), through the
MCP server at `/mcp` or the same HTTP endpoints. Plans and comments are private: you read
them on each run's and assistant's page in the studio, on the entry, and under the studio's
"comments", which starts with the questions waiting on you. Assistants can't add to `home`. Make a board for each effort and list its assistants:

```bash
curl -X POST localhost:8000/api/boards -H "Authorization: Bearer $OWNER_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"slug": "folding", "name": "Computational folding", "assistants": ["scout"],
         "description": "Designers, papers, tools and physical works. Enough at ~80 entries."}'
```

An assistant's entries arrive
**unlisted** and signed (`added_by: assistant:scout`); publish the ones you want from the studio
page. Assistants can't publish, delete, or edit your entries, can't add a link that's already
there, and can make `ASSISTANT_WRITES_PER_HOUR` writes an hour (default 60) and
`ASSISTANT_NOTES_PER_HOUR` comments and plans (default 120), across all their tokens.

## Tokens are runs

An assistant has no token of its own. Every token is a **run**: one session, whatever the
harness does with it, and everything done with that token is recorded under the run's id.
Issue one from the studio ("issue token" on an assistant), or with the owner password:

```bash
curl -X POST localhost:8000/api/runs -H "Authorization: Bearer $OWNER_TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"assistant": "scout", "boards": ["*"], "minutes": 43200}'
```

A token is access only. What the assistant is for is its **manifest**, set on the assistant
(`PATCH /api/assistants/scout` with `"manifest": "..."`): its objective, focus, which add-ons it
uses for what and what it hands back, written into every run's prompt. What to do in one
session you tell it in its harness, after the kit's prompt.

- `boards` lists the boards it may reach, or `["*"]` for every board its assistant is signed on
  to (now or later). Every call is also checked against the assistant's boards at that moment.
- `minutes` is how long it works: `RUN_MINUTES` unless asked (4 hours), at most
  `RUN_MINUTES_MAX` (90 days). There's no renewing: issue a new token.
- `addons`: all its assistant's add-ons unless it lists fewer.

The reply is the run's **kit**, shown once, and nothing in it ties you to one harness: the
`token`, `mcp_url` (the studio's MCP server) and `api_url` (the same actions over plain HTTP),
and the `prompt`. Any MCP client, any box that calls an LLM with tools, or a script can use
those.

**Sandboxes.** `setups.pi.command` and `setups.claude_code.command` are one line each, to
paste in an empty folder wherever that harness is installed. It fetches the run's setup
script with the token alone (`GET /api/runs/current/sandbox.sh?harness=pi`; the same as JSON
at `/api/runs/current/sandbox`, or by id at `/api/runs/{id}/sandbox.sh`), which makes
`./open-studio-run-<id>/`; writes the run's prompt, its AGENTS.md (`CLAUDE.md` for Claude
Code), its skills (the core two and its assistant's, files and all) and the studio's
MCP server (reading the token from `OPEN_STUDIO_TOKEN`) into it; sets `OPEN_STUDIO_API_URL`,
`OPEN_STUDIO_MCP_URL` and `OPEN_STUDIO_RUN`; and starts the harness there with only the run's
tools (the `code` add-on adds a shell and file editing, `web` the harness's web tools).
Nothing outside that folder is touched. The harness and its model key (e.g.
`OPENROUTER_API_KEY`) belong to the sandbox, never to the studio. `sandbox/` at the repo root
is an image that does this at start from the studio's address and the token; see
`sandbox/README.md`. Another harness gets its own parts file beside `pi_setup.py`.

**Skills** come from the assistant resources: `ASSISTANT_RESOURCES` lists folders on this machine or
in public GitHub repositories (`github:owner/repo@ref/path`), first one winning a name. Left
empty, it's this repo's `skills/` folder, which works locally. The deployed backend has no
copy of it: a deploy from GitHub Actions points it at this repo's `skills/` at the commit
being deployed, so the skills always match the server; `[assistants] resources` in deploy.toml
overrides that (e.g. `github:CollinWen/assistant-resources@main/skills`). `GET /api/skills`
lists them; an assistant's skills must be among them.

The token reads `run.<scopes>.<signature>`: the middle part is plain JSON (decode it to
see the run, assistant, scopes and expiry), signed with `RUN_TOKEN_SECRET` so it can't be
widened. It stops when it runs out, when the assistant calls `finish_run`, when you finish it
(`POST /api/runs/{id}/finish`), or when you pause or remove the assistant. Entries, comments and plans
made on it carry its `run_id`; `GET /api/runs/{id}` shows what it added, its counts and its
summary, and each run has its own page in the studio (`/studio/runs/<id>`) with all of it. The sandbox's own add-ons (`web`,
`code`, `github`) aren't run by the studio, so the harness enforces them (a setup's
`allowed_tools`), and what they reach depends on the sandbox's own network and credentials.

## Add-ons

An add-on is anything an assistant can be given beyond the studio, defined once on the studio's
add-ons page (`/studio/addons`) and given to assistants by name. Five are built in: the sandbox's
own tools (`web`, `code`, `github`), which the harness provides, and the studio's own `search`
(`SEARCH_WEB`, through OpenRouter's web plugin, on the studio's OpenRouter key) and `read`
(`READ_LINK`, the link readers plus a page's own words). Any other is an outside service's tools
(email, calendar, Notion, ...) run on [Composio](https://composio.dev) as an account you
connected. No assistant ever holds a key: its run token is the only one it has, and its add-ons
stop with it.

**One door, your picks, one record.** Every call to a studio or Composio add-on goes through the
studio (`addons/relay.py`), which checks it against your pick for that action on the assistant's
page (`addons/action_picks.py`):

- **on**: run at once.
- **ask**: kept as *waiting* on the run's page until you approve it (the studio runs it then, as
  the run, and keeps the result for the run to fetch with `get_addon_call`) or decline it.
- **off** (every action until you pick it): refused before anything is sent, and never listed to
  the run, so its prompt carries only what it may use.

Every call, whatever came of it (done, failed, refused, waiting, declined), is one line with its
arguments on the run's page and on the add-on's (`addons/call_record.py`, `GET /api/addon-calls`).
Picks are read on every call, so a change reaches live runs at once. A lead gives the assistants
it leads no action more than its own pick.

Each add-on has a **guide**, in markdown: what it is, what it's for, how it works, what to
watch. A new one starts from a template (`guide_templates.py`); change it on the add-ons
page. On an assistant's page you pick its add-ons, its actions, and can write instructions for
each ("draft replies; never send"). All go into the AGENTS.md of each of its runs, so the
assistant knows what it has and how you want it used.

Setting up Composio, once:

1. In Composio, make a project and copy its API key into deploy.toml (`[composio] api_key`),
   or `COMPOSIO_API_KEY` in `backend/.env`. Every account belongs to one Composio user,
   `open-studio` by default (`COMPOSIO_USER_ID`).
2. On the add-ons page, "add add-on": the name assistants know it by (`email`) and the toolkit
   as Composio names it (`gmail`). Then "connect": you sign in on Composio's own page, which
   sends you back to the studio with the new account; the studio checks it with Composio
   before keeping it.
3. Pick what each assistant may do with it on that assistant's page. A saved Composio session
   policy (`COMPOSIO_POLICY`, `sc_...`) is optional, a second guard behind your picks.

Each run gets a Composio session of its own, made the first time it uses one of those add-ons
(`addons/composio_session.py`): only its connected add-ons with an action picked, each acting as
its add-on's connected account. An add-on that isn't connected yet is never run, so no call falls
back on another account of the same service, and an assistant can have only one add-on per
service. The session is made again when an account or the policy changes. Besides the pick, the
token's scopes must name the add-on, its assistant must still have it, and the assistant must be
under `ASSISTANT_ADDON_CALLS_PER_HOUR` (default 200). Removing an add-on takes it off every
assistant, picks and all. Assistants call `list_addon_tools`, `call_addon_tool` and
`get_addon_call` (MCP), or `GET /api/addon-tools`, `POST /api/addon-tools/{tool}` with
`{"arguments": {...}}` and `GET /api/addon-tools/calls/{id}` (HTTP).

## Signing in with Google later

The owner signs in with the password today. Two files decide that, so switching to
Google sign-in (Firebase Auth, on the same Firebase project as the site) touches only them:
`app/auth/owner_auth.py` (accept a Firebase ID token for your account as well as the
password) and `frontend/src/api/ownerSignIn.ts` with `OwnerSignInForm.tsx` (sign in with
Google, send the ID token). Scripts, deploys and the iOS app keep using the password.

## Deploy (Fly.io + Cloudflare R2)

The backend runs on Fly.io with the SQLite file on a persistent volume (`/data`).
Uploaded media goes to a Cloudflare R2 bucket, served at `media.yourdomain.com`.
Files: `Dockerfile` (the container), `fly.toml` (Fly settings), `.dockerignore`.

**1. R2 bucket (Cloudflare dashboard)**
- R2 → Create bucket, e.g. `open-studio-media`.
- Bucket → Settings → Custom domains → add `media.yourdomain.com`.
- Bucket → Settings → CORS policy: allow `GET` from `https://yourdomain.com`
  (lets the site read image pixels, e.g. for cover colors, and read write-ups to show them).
- R2 → Manage API tokens → create a token with **Object Read & Write** on that bucket.
  Note the Access Key ID, Secret Access Key and your Account ID.

**2. Fly app (from this folder, first time only)**
```bash
fly auth login
fly launch --no-deploy --copy-config      # note the app name it picks
fly volumes create studio_data --size 1   # 1 GB is plenty for the database
```
Put the app name and the R2 keys in `deploy.toml` at the repo root, then from the root:
```bash
python deploy.py backend
```
It sends every setting as a Fly secret and deploys on one machine (SQLite needs exactly one).

**3. api.yourdomain.com**
```bash
fly certs add api.yourdomain.com
```
Add the DNS records it prints in Cloudflare, set to **DNS only** (grey cloud).

Later deploys happen on every push to `main` (see the root README), or by hand with
`python deploy.py backend`, which first snapshots the database volume. Logs: `fly logs`. Fly snapshots the volume daily;
`fly ssh sftp get /data/studio.db` copies the database to your computer (also copy
`/data/studio.db-wal` if it exists: the database runs in WAL mode, and recent writes can still be in that file).
