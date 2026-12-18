/**
 * Add-on data shapes, matching backend/app/features/addons/schemas.py: one
 * thing an assistant can use beyond the studio, defined once for every assistant
 * (one of the sandbox's own tools, or an outside service's tools run on
 * Composio), with the guide that explains it in AGENTS.md; and one tool of
 * a Composio toolkit, to look through.
 */

export type AddonKind = "sandbox" | "composio";

export interface Addon {
  /** How assistants and runs name it: lowercase letters, digits and dashes. */
  name: string;
  /** "sandbox": a tool of the sandbox itself; "composio": an outside service's tools, run on Composio. */
  kind: AddonKind;
  /** web, code, github or browser for a sandbox add-on; Composio's toolkit name ("gmail") otherwise. */
  service: string;
  /** The Composio connected account it acts as ("ca_…"); "" until it's connected, and always for the sandbox's own. */
  account: string;
  /** What it is, what it's for, how it works, what to watch. Goes into the AGENTS.md of every run that has it, as written. */
  guide: string;
  /** A github add-on's repositories ("owner/name"): its runs get a one-hour token reaching only these. Empty: the sandbox's own credentials. */
  repositories: string[];
  created_at: string;
  /** The sandbox's own (web, code, github, browser): always there, can't be removed. */
  built_in: boolean;
}

/** The sandbox's own tools a sandbox add-on can stand for (backend/app/features/addons/sandbox_addons.py). */
export const SANDBOX_SERVICES = ["web", "code", "github", "browser"] as const;

/** A GitHub repository as GitHub writes it: "owner/name". */
export const REPOSITORY_NAME = /^[A-Za-z0-9][A-Za-z0-9-]{0,38}\/[A-Za-z0-9._-]{1,100}$/;

/** An add-on's name, as the backend takes it. */
export const ADDON_NAME = /^[a-z0-9][a-z0-9-]{0,39}$/;

/** A Composio toolkit's name, as Composio writes it: "gmail", "googledrive", "exa". */
export const TOOLKIT_NAME = /^[a-z0-9][a-z0-9_]{0,59}$/;

/** One tool of a Composio toolkit. */
export interface CatalogTool {
  /** Composio's name for it, e.g. "GMAIL_CREATE_EMAIL_DRAFT". */
  tool: string;
  name: string;
  description: string;
  /** Composio's hints, e.g. "readOnlyHint", "destructiveHint". */
  tags: string[];
}
