/**
 * Add-on data shapes, matching backend/app/features/addons/schemas.py: one
 * thing an assistant can use beyond the studio, defined once for every assistant
 * (one of the sandbox's own tools, the studio's own search and read, or an
 * outside service's tools run on Composio), with the guide that explains it in
 * AGENTS.md; one of its actions, to pick on, ask or off for an assistant; and
 * one call a run made to an action, as the run's record keeps it.
 */

export type AddonKind = "sandbox" | "studio" | "composio";

/** What an assistant may do with one action: run it at once, ask the owner first, or not at all. */
export type ActionPick = "on" | "ask" | "off";

/** An assistant's picks, by add-on, then action; an action not named is off. */
export type AddonPicks = Record<string, Record<string, "on" | "ask">>;

export interface Addon {
  /** How assistants and runs name it: lowercase letters, digits and dashes. */
  name: string;
  /** "sandbox": a tool of the sandbox itself; "studio": run by the studio (search, read); "composio": an outside service's tools, run on Composio. */
  kind: AddonKind;
  /** web, code or github for a sandbox add-on; search or read for a studio one; Composio's toolkit name ("gmail") otherwise. */
  service: string;
  /** The Composio connected account it acts as ("ca_…"); "" until it's connected, and always for the sandbox's own. */
  account: string;
  /** What it is, what it's for, how it works, what to watch. Goes into the AGENTS.md of every run that has it, as written. */
  guide: string;
  created_at: string;
  /** web, code, github, search and read: always there, can't be removed. */
  built_in: boolean;
}

/** The sandbox's own tools a sandbox add-on can stand for. */
export const SANDBOX_SERVICES = ["web", "code", "github"] as const;

/** An add-on's name, as the backend takes it. */
export const ADDON_NAME = /^[a-z0-9][a-z0-9-]{0,39}$/;

/** A Composio toolkit's name, as Composio writes it: "gmail", "googledrive", "exa". */
export const TOOLKIT_NAME = /^[a-z0-9][a-z0-9_]{0,59}$/;

/** One action of an add-on: the studio's own, or a Composio toolkit's tool. */
export interface CatalogTool {
  /** Its name, e.g. "GMAIL_CREATE_EMAIL_DRAFT" or "SEARCH_WEB". */
  tool: string;
  name: string;
  description: string;
  /** Composio's hints, e.g. "readOnlyHint", "destructiveHint". */
  tags: string[];
}

/** What came of a call: done, failed (it ran, and the service said why), refused (never sent),
 * waiting (an "ask" action, on the owner) or declined (by the owner). */
export type AddonCallState = "done" | "failed" | "refused" | "waiting" | "declined";

/** One line of a run's record of add-on calls. */
export interface AddonCall {
  id: string;
  run_id: string;
  assistant: string;
  addon: string;
  tool: string;
  arguments: Record<string, unknown>;
  state: AddonCallState;
  /** Why it was refused, declined or failed. */
  reason: string;
  created_at: string;
  answered_at: string | null;
}
