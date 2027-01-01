"""
Run API shapes: what the owner sends to issue a token (start a run), what
anyone allowed gets back about one (with its task, if it has one), the link to the harness's session an
assistant leaves on its run, the kit (everything any harness needs to set an
assistant to work, plus one line per harness that sets up a sandbox for it),
and that sandbox setup itself: the files a fresh sandbox writes and the
command that starts its harness.
A run token only goes over the wire once, in the kit.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

# In a run's boards: every board its assistant is signed on to, now or later.
ALL_BOARDS = "*"
# The harnesses a sandbox can be set up for (runs/sandbox_setup.py).
HarnessName = Literal["pi", "claude_code"]
SESSION_URL_MAX_LENGTH = 500
TASK_MAX_LENGTH = 4000
LOG_LINES_MAX_LENGTH = 20_000


class RunCreate(BaseModel):
    assistant: str
    # The boards it may add to and log on: slugs, or ["*"] for all its assistant's boards.
    boards: list[str] = Field(min_length=1)
    # Leave out for all its assistant's add-ons; a narrower list gives fewer.
    addons: list[str] | None = None
    # How long its token works; the default and the most allowed are in config.py.
    minutes: int | None = Field(default=None, ge=1)
    # What this session is for, written into its prompt. Empty: whatever runs it says.
    task: str = Field(default="", max_length=TASK_MAX_LENGTH)
    # The model for this run only (an OpenRouter id, for Pi). Empty: its assistant's, or the studio's.
    model: str = Field(default="", max_length=200)
    # Start its sandbox now, on the launcher (runs/launcher.py), instead of by hand from the kit.
    # Such a run is short: TRIGGER_RUN_MINUTES unless asked, at most LAUNCHED_RUN_MINUTES_MAX.
    launch: bool = False


class RunFinish(BaseModel):
    summary: str = ""


class RunStatus(BaseModel):
    """The assistant's one line on what its run is doing now."""

    text: str = Field(min_length=1, max_length=200)


class RunLogLines(BaseModel):
    """What the run's sandbox printed since it last sent something."""

    text: str = Field(min_length=1, max_length=LOG_LINES_MAX_LENGTH)


class RunLogOut(BaseModel):
    text: str
    # Whether older lines were dropped.
    trimmed: bool
    updated_at: datetime | None


class RunSession(BaseModel):
    """Where the harness keeps its own record of the run, e.g. a claude.ai/code session."""

    url: str = Field(max_length=SESSION_URL_MAX_LENGTH)

    @field_validator("url")
    @classmethod
    def _web_address(cls, value: str) -> str:
        value = value.strip()
        if not value.startswith(("https://", "http://")):
            raise ValueError("A session link must start with https:// or http://")
        return value


class RunOut(BaseModel):
    id: str
    assistant: str
    # The id of the assistant it was issued to (assistants/models.py).
    assistant_id: str
    # Slugs, or ["*"]: every board its assistant is signed on to.
    boards: list[str]
    # The add-ons it may use, by name.
    addons: list[str]
    started_by: str
    # What this session is for (the owner's note, or what set it off), and how many hand-offs led to it.
    task: str
    depth: int
    # The model it uses in Pi; empty when the sandbox decides.
    model: str
    # Where its sandbox was started ("fly:<machine id>"), or why it couldn't be ("failed: ...").
    launched_on: str
    # Its sandbox on Fly, where its logs are; empty when the studio didn't start one.
    sandbox_page: str
    created_at: datetime
    expires_at: datetime
    finished_at: datetime | None
    # Where to watch the assistant work, in its harness; empty until the assistant sets it.
    session_url: str
    summary: str
    # starting (issued, nothing heard yet), working (its assistant has called in), done (finished:
    # its token retired, its sandbox stopped) or expired (its time ran out first).
    state: Literal["starting", "working", "done", "expired"]
    # The assistant's one line on what it's doing now.
    status: str
    started_at: datetime | None
    # What it may do, as written in its token.
    scopes: list[str]
    # Entries it added.
    added: list[str]
    # How many plans and comments it wrote.
    plans: int
    comments: int
    # When it last did anything: called the studio (to the minute), wrote, added or finished.
    last_active_at: datetime
    # When its sandbox last sent something to its log; null when it has none.
    logged_at: datetime | None


class HarnessSetup(BaseModel):
    """A ready way to run the kit in one particular harness."""

    # One line to paste into a shell where that harness is installed: it sets up a sandbox
    # folder for the run (prompt, AGENTS.md, skills, studio connection) and starts the assistant.
    command: str
    # That harness's names for the tools the run may use.
    allowed_tools: list[str]


class RunKit(BaseModel):
    """Returned once, when a run starts. Everything outside `setups` works with any
    harness: send `token` as `Authorization: Bearer <token>` to `mcp_url` (MCP) or
    `api_url` (plain HTTP), give the model `prompt`, and allow only the run's tools."""

    run: RunOut
    token: str
    mcp_url: str
    api_url: str
    # Who the assistant is (its manifest), how to reach the studio, the run's limits.
    prompt: str
    # The shell script that sets up a sandbox for the run whose token fetches it;
    # add ?harness=claude_code for Claude Code (Pi otherwise).
    sandbox_url: str
    # By harness name ("pi", "claude_code"): one line that sets up a sandbox and starts the assistant.
    setups: dict[str, HarnessSetup]


class SandboxFile(BaseModel):
    # Where it goes, inside the run's folder.
    path: str
    # Its bytes, base64 encoded (a skill may hold pictures).
    content_base64: str


class SandboxPicture(BaseModel):
    """A picture the sandbox fetches itself, from where it lives."""

    path: str
    url: str


class SandboxSetup(BaseModel):
    """Everything a fresh sandbox needs to start one run in one harness. Holds no secret:
    the token is read from OPEN_STUDIO_TOKEN only when the harness starts."""

    run_id: str
    harness: HarnessName
    # The folder it all goes in, made where the setup runs.
    folder: str
    files: list[SandboxFile]
    # Fetched into it too; one that can't be is left out.
    pictures: list[SandboxPicture]
    # The skills written into it, by name.
    skills: list[str]
    # What the sandbox must already have: the harness's program and these environment variables.
    program: str
    env: list[str]
    # What the setup sets for the harness besides the token: where the studio is, and the run.
    exports: dict[str, str]
    # The shell command that starts the harness inside the folder.
    command: str
    # The harness's names for the tools the run may use.
    allowed_tools: list[str]


PLAN_MAX_LENGTH = 2000


class PlanCreate(BaseModel):
    text: str = Field(min_length=1, max_length=PLAN_MAX_LENGTH)
    # The board it's about; left out on a run that reaches one board, it's that one.
    board: str | None = None


class RunNoteOut(BaseModel):
    id: str
    run_id: str | None
    assistant: str
    board: str | None
    # "plan" (older lines may be a thought, finding or question about no entry).
    type: str
    text: str
    created_at: datetime
