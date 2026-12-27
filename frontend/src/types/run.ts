/**
 * Run data shapes, matching backend/app/features/runs/schemas.py: a run is
 * one session of one assistant, which is one token: what it may reach and for how
 * long; what the owner sends to issue one; and the kit that comes back once,
 * with the token; and a run's notes (its plans). What the assistant is for is its
 * manifest (types/assistant.ts).
 */

/** starting (issued, nothing heard yet), working (its assistant has called in), done (finished:
 * token retired, sandbox stopped) or expired (ran out first). */
export type RunState = "starting" | "working" | "done" | "expired";

/** In a run's boards: every board its assistant is signed on to, now or later. */
export const ALL_BOARDS = "*";

export interface Run {
  id: string;
  assistant: string;
  /** The id of the assistant it was issued to (types/assistant.ts). */
  assistant_id: string;
  /** Slugs, or ["*"]: every board its assistant is signed on to. */
  boards: string[];
  /** The add-ons it may use, by name: its assistant's, or fewer. */
  addons: string[];
  /** "owner", or "trigger:mention" / "trigger:entry" / "trigger:schedule". */
  started_by: string;
  /** What this session is for: the owner's note, or what set it off. "" when its harness says. */
  task: string;
  /** How many hand-offs led to it: 0 when the owner started it. */
  depth: number;
  /** The model it uses in Pi; "" when the sandbox decides (or for a run from before this was kept). */
  model: string;
  /** Where its sandbox was started ("fly:<machine id>"), or why it couldn't be ("failed: ..."). */
  launched_on: string;
  /** Its sandbox on Fly, where its logs are; "" when the studio didn't start one. */
  sandbox_page: string;
  created_at: string;
  expires_at: string;
  finished_at: string | null;
  /** The harness's own page for this run (e.g. a claude.ai/code session); "" until the assistant sets it. */
  session_url: string;
  /** What the assistant says it did, left when it finished. */
  summary: string;
  state: RunState;
  /** The assistant's one line on what this run is doing now. */
  status: string;
  /** When its assistant first called in; null while it's starting. */
  started_at: string | null;
  scopes: string[];
  /** Ids of the entries it added. */
  added: string[];
  /** How many plans and comments it wrote. */
  plans: number;
  comments: number;
  /** When it last did anything: called the studio (to the minute), wrote, added or finished. */
  last_active_at: string;
  /** When its sandbox last sent something to its log; null when it has none. */
  logged_at: string | null;
}

/** One line of a run's own record: a plan (older ones may be a thought, finding or question about no entry). */
export interface RunNote {
  id: string;
  run_id: string | null;
  assistant: string;
  board: string | null;
  type: string;
  text: string;
  created_at: string;
}

/** What a run's sandbox printed, the newest part (backend: runs/run_log.py). */
export interface RunLog {
  text: string;
  /** Whether older lines were dropped. */
  trimmed: boolean;
  updated_at: string | null;
}

/** What the owner sends to issue a token. */
export interface RunCreate {
  assistant: string;
  boards: string[];
  /** Leave out for all its assistant's add-ons. */
  addons?: string[];
  minutes: number;
  /** What this session is for, written into its prompt. */
  task?: string;
  /** The model for this run only; leave out for its assistant's. */
  model?: string;
  /** Start its sandbox now, on the studio's launcher (a Fly machine); such a run is short. */
  launch?: boolean;
}

/** A ready way to run the kit in one particular harness. */
export interface HarnessSetup {
  /** One line to paste in an empty folder where that harness is installed: it sets up the run's sandbox there and starts it. */
  command: string;
  /** That harness's names for the tools the run may use. */
  allowed_tools: string[];
}

/** Returned once, when a token is issued: the token is never shown again. */
export interface RunKit {
  run: Run;
  token: string;
  mcp_url: string;
  api_url: string;
  prompt: string;
  /** The script that sets up a sandbox for whichever run's token fetches it (?harness=claude_code for Claude Code). */
  sandbox_url: string;
  /** By harness name ("pi", "claude_code"): one line that sets up a sandbox and starts the assistant. */
  setups: Record<string, HarnessSetup>;
}
