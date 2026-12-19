"""
Settings: every value the backend reads from the environment, in one place.

Values come from backend/.env (see .env.example) or the shell. Nothing else
in the backend reads environment variables directly.
"""

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
# This repository's own skills folder: where skills are read from when ASSISTANT_RESOURCES is empty.
REPO_SKILLS_DIR = BACKEND_DIR.parent / "skills"


def _load_dotenv() -> None:
    """Read backend/.env as KEY=VALUE lines. Values already set in the shell win."""
    env_file = BACKEND_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


_load_dotenv()


@dataclass(frozen=True)
class Settings:
    # Owner access: the password-like token for the admin page and capture API.
    owner_token: str = os.environ.get("OWNER_TOKEN", "")

    # How many entries one assistant may add or edit per hour. Each write costs an LLM call.
    assistant_writes_per_hour: int = int(os.environ.get("ASSISTANT_WRITES_PER_HOUR", "60"))
    # How many comments and plans one assistant may write per hour.
    assistant_notes_per_hour: int = int(os.environ.get("ASSISTANT_NOTES_PER_HOUR", "120"))
    # How many add-on tools one assistant may call per hour (features/addons/): each may cost a
    # paid API call (an Exa search, say) on one of your accounts.
    assistant_addon_calls_per_hour: int = int(os.environ.get("ASSISTANT_ADDON_CALLS_PER_HOUR", "200"))

    # Runs: every token an assistant works with is a run (features/runs/): one session, with
    # what it may do written into it. Tokens are signed with RUN_TOKEN_SECRET; left empty, a
    # secret is made from OWNER_TOKEN, so changing the password also ends every run.
    run_token_secret_setting: str = os.environ.get("RUN_TOKEN_SECRET", "")
    # How long a run's token works unless asked otherwise (4 hours), and the most it may be
    # given (90 days), in minutes.
    run_minutes: int = int(os.environ.get("RUN_MINUTES", str(4 * 60)))
    run_minutes_max: int = int(os.environ.get("RUN_MINUTES_MAX", str(90 * 24 * 60)))
    # Sites a run's session link may go to (the harness's own page for the session), comma
    # separated. A site also covers its subdomains. Empty: any web address.
    session_link_sites: tuple[str, ...] = tuple(
        site.strip().lower()
        for site in os.environ.get("SESSION_LINK_SITES", "claude.ai").split(",")
        if site.strip()
    )
    # Triggers (runs/trigger_firing.py): a mention of an assistant, a new entry on its board or a
    # time of day starts a run for it, if the owner gave it a trigger for that. How long a
    # triggered run's token
    # works; how many triggered runs one assistant may have a day (each costs a model's session);
    # and how many hand-offs deep a chain of them may go (A mentions B mentions C...), so assistants
    # can't keep starting each other.
    trigger_run_minutes: int = int(os.environ.get("TRIGGER_RUN_MINUTES", "60"))
    trigger_runs_per_day: int = int(os.environ.get("TRIGGER_RUNS_PER_DAY", "6"))
    trigger_depth_max: int = int(os.environ.get("TRIGGER_DEPTH_MAX", "3"))
    # A run whose sandbox the studio starts (a trigger, or the owner's "start now") is always
    # short: at most this long, so nothing left running can go on and on.
    launched_run_minutes_max: int = int(os.environ.get("LAUNCHED_RUN_MINUTES_MAX", "120"))
    # The studio's clock (runs/run_clock.py): once a minute it fires schedule triggers and stops
    # the sandboxes of runs that ran out. Off in tests. Fires only while the backend is awake.
    run_clock: bool = os.environ.get("RUN_CLOCK", "true").lower() != "false"

    # The studio's GitHub App (integrations/github_app.py): a github add-on that names repositories
    # gives its runs one-hour tokens reaching only those (addons/github_access.py). Leave either
    # empty for none; such add-ons then refuse, and git uses whatever the sandbox holds.
    github_app_id: str = os.environ.get("GITHUB_APP_ID", "")
    github_app_private_key: str = os.environ.get("GITHUB_APP_PRIVATE_KEY", "")

    # The launcher (runs/launcher.py): where a triggered run, or one the owner starts now, gets a
    # sandbox. A Fly machine in its own app (SANDBOX_FLY_APP) from the sandbox/ image, which
    # destroys itself when the harness exits. The harness's model key is a Fly secret on that
    # app, never here. FLY_API_TOKEN may only reach that app (fly tokens create deploy -a <app>).
    # Leave either empty to turn launching off: runs are then only started by hand from a kit.
    fly_api_token: str = os.environ.get("FLY_API_TOKEN", "")
    sandbox_fly_app: str = os.environ.get("SANDBOX_FLY_APP", "")
    # The image its machines run; empty: the app's own, registry.fly.io/<app>:latest.
    sandbox_image: str = os.environ.get("SANDBOX_IMAGE", "")
    # The harness the sandbox starts (pi or claude_code), and the machine's size and region.
    sandbox_harness: str = os.environ.get("SANDBOX_HARNESS", "pi")
    # The OpenRouter model a run uses in Pi, unless the owner picks one on the settings page.
    # Empty: Pi's own default (its settings in the sandbox).
    sandbox_model: str = os.environ.get("SANDBOX_MODEL", "")
    sandbox_memory_mb: int = int(os.environ.get("SANDBOX_MEMORY_MB", "1024"))
    sandbox_region: str = os.environ.get("SANDBOX_REGION", "")
    # Start sandboxes without making the request wait on Fly. Off in tests.
    launch_in_background: bool = os.environ.get("LAUNCH_IN_BACKGROUND", "true").lower() != "false"
    fly_machines_url: str = os.environ.get("FLY_MACHINES_URL", "https://api.machines.dev/v1")

    # This API's public address, put in each run's kit so the assistant knows where to connect
    # (e.g. https://api.yourdomain.com). Empty: the address the request came in on.
    public_api_url: str = os.environ.get("PUBLIC_API_URL", "")

    # Assistant resources: where the skills assistants can be given are read from (features/skills/),
    # comma separated, first source winning when two hold the same skill. Each is a folder
    # on this machine, or a folder in a public GitHub repository at a branch, tag or commit:
    # "github:owner/repo@ref/path" (e.g. github:CollinWen/open-studio@main/skills).
    # Empty: this repository's own skills/ folder, when it's there (local development).
    assistant_resources: tuple[str, ...] = tuple(
        source.strip() for source in os.environ.get("ASSISTANT_RESOURCES", "").split(",") if source.strip()
    ) or ((str(REPO_SKILLS_DIR),) if REPO_SKILLS_DIR.is_dir() else ())
    # How long the skills read from those sources are kept before they're read again.
    assistant_resources_cache_minutes: int = int(os.environ.get("ASSISTANT_RESOURCES_CACHE_MINUTES", "10"))

    # Composio (integrations/composio_client.py): runs the tools of outside services (email,
    # search, ...) for assistants' add-ons, as accounts you connected. The key stays here: assistants call
    # through the studio (features/addons/), which checks each call against the run first.
    # Leave the key empty to turn Composio add-ons off.
    composio_api_key: str = os.environ.get("COMPOSIO_API_KEY", "")
    # The Composio user your connected accounts belong to (one for the whole studio).
    composio_user_id: str = os.environ.get("COMPOSIO_USER_ID", "open-studio")
    # Optional: the saved session policy ("sc_...") built in Composio's dashboard (Sessions,
    # Configs) that every run's session starts from: what's too risky for any assistant lives there.
    composio_policy: str = os.environ.get("COMPOSIO_POLICY", "")
    composio_base_url: str = os.environ.get("COMPOSIO_BASE_URL", "https://backend.composio.dev")

    # Linq (integrations/linq_client.py): the studio's own phone line, so the owner can text the
    # studio (features/texting/). The key and the line come from Linq's dashboard; the webhook
    # secret is the one Linq gives the subscription that posts to /api/texting/webhook.
    # Leave the key empty to turn texting off.
    linq_api_key: str = os.environ.get("LINQ_API_KEY", "")
    linq_webhook_secret: str = os.environ.get("LINQ_WEBHOOK_SECRET", "")
    # The studio's line, in E.164 (+15551234567): what the owner texts, and what codes come from.
    linq_phone_number: str = os.environ.get("LINQ_PHONE_NUMBER", "")
    # The model the studio talks with over text (it needs tools), and the one that hears voice memos.
    texting_model: str = os.environ.get("TEXTING_MODEL", "anthropic/claude-haiku-5.5")
    voice_model: str = os.environ.get("VOICE_MODEL", "google/gemini-2.5-flash")
    # Answer texts in a background thread (tests turn it off to answer before the webhook returns).
    text_in_background: bool = os.environ.get("TEXT_IN_BACKGROUND", "true").lower() != "false"

    # OpenRouter: one key covers every model below. These are the defaults: the owner can pick
    # others on the studio's settings page (features/model_settings/), kept in the database.
    openrouter_api_key: str = os.environ.get("OPENROUTER_API_KEY", "")
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    tag_model: str = os.environ.get("TAG_MODEL", "z-ai/glm-5.3-flash")
    # Chooses each assistant's skills from the catalog (assistants/skill_choice.py), at most
    # SKILLS_CHOSEN_MAX of them, beside the ones every run gets and the owner's own.
    skill_model: str = os.environ.get("SKILL_MODEL", "z-ai/glm-5.3-flash")
    skills_chosen_max: int = int(os.environ.get("SKILLS_CHOSEN_MAX", "8"))
    embedding_model: str = os.environ.get("EMBEDDING_MODEL", "openai/text-embedding-3-small")
    # A model that can look at pictures, used to describe each picture in words before embedding.
    picture_model: str = os.environ.get("PICTURE_MODEL", "google/gemini-2.5-flash-lite")
    # Read entries (pictures, source link, tags, embedding) after saving, without making the save wait.
    # Off in tests, so the reading happens before the request returns.
    read_in_background: bool = os.environ.get("READ_IN_BACKGROUND", "true").lower() != "false"
    # How many of an entry's pictures are read, and the largest stored file sent to be read.
    pictures_read_per_entry: int = int(os.environ.get("PICTURES_READ_PER_ENTRY", 8))
    picture_max_bytes_for_reading: int = int(os.environ.get("PICTURE_MAX_BYTES_FOR_READING", 8_000_000))
    # How much of a source link's own text (a video's description, a post's caption) is kept.
    source_text_for_meaning: int = int(os.environ.get("SOURCE_TEXT_FOR_MEANING", 3000))

    # Local storage: the database file, and uploaded images when R2 isn't set up.
    data_dir: Path = Path(os.environ.get("DATA_DIR", BACKEND_DIR / "data"))

    # Which websites may call this API from a browser. Comma-separated for several
    # (e.g. your domain and the Firebase default address).
    frontend_origin: str = os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173")

    # Cloudflare R2 (production media storage). Leave empty to store uploads on disk.
    r2_account_id: str = os.environ.get("R2_ACCOUNT_ID", "")
    r2_access_key_id: str = os.environ.get("R2_ACCESS_KEY_ID", "")
    r2_secret_access_key: str = os.environ.get("R2_SECRET_ACCESS_KEY", "")
    r2_bucket: str = os.environ.get("R2_BUCKET", "")
    # The bucket's public address, e.g. https://media.yourdomain.com
    media_public_url: str = os.environ.get("MEDIA_PUBLIC_URL", "")
    # The largest write-up (HTML, embedded pictures included) the studio will store.
    writeup_max_bytes: int = int(os.environ.get("WRITEUP_MAX_BYTES", 5_000_000))
    # The largest picture or video an assistant may upload (media/upload_check.py).
    assistant_upload_max_bytes: int = int(os.environ.get("ASSISTANT_UPLOAD_MAX_BYTES", 20_000_000))
    # How much of an entry's write-up text goes into its tags and embedding (the start of it).
    writeup_text_for_meaning: int = int(os.environ.get("WRITEUP_TEXT_FOR_MEANING", 6000))

    @property
    def frontend_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_origin.split(",") if origin.strip()]

    @property
    def run_token_secret(self) -> bytes:
        """The key run tokens are signed with; empty when there is neither setting."""
        if self.run_token_secret_setting:
            return self.run_token_secret_setting.encode()
        if self.owner_token:
            return hashlib.sha256(f"open-studio run tokens:{self.owner_token}".encode()).digest()
        return b""

    @property
    def r2_enabled(self) -> bool:
        return bool(self.r2_account_id and self.r2_bucket and self.media_public_url)

    @property
    def database_path(self) -> Path:
        return self.data_dir / "studio.db"

    @property
    def media_dir(self) -> Path:
        return self.data_dir / "media"


settings = Settings()
