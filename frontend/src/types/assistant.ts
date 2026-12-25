/**
 * Assistant data shapes, matching backend/app/features/assistants/schemas.py.
 */

import type { ChosenSkill } from "./skill";

/** One thing an assistant learned and saved for its own later runs (backend assistants/lessons.py). */
export interface Lesson {
  id: string;
  text: string;
  /** What happened that taught it this. */
  because: string;
  run_id: string;
  saved_at: string;
}

/**
 * An assistant as the studio's lists hold it: everything but its manifest
 * (its standing job, written into every run's prompt), which is long and read
 * only on its own page (api/assistantsApi.ts: fetchManifest).
 */
export interface Assistant {
  name: string;
  /** Its own short id, shown beside its name and never changed; a later assistant given the same name gets another. */
  id: string;
  /** One line on what it's for, for the assistant lists. */
  description: string;
  /** A paused assistant can read, but not add or log anything. */
  active: boolean;
  last_seen_at: string | null;
  created_at: string;
  /** Boards it's signed on to. */
  boards: string[];
  /** Skills the owner gave it by hand, by name (folders in the assistant resources). */
  skills: string[];
  /** Skills the studio chose for it from its setup, each with why; every run gets them too. */
  chosen_skills: ChosenSkill[];
  /** When they were chosen; whether a new choice is under way now. */
  skills_chosen_at: string | null;
  skills_choosing: boolean;
  /** Skills the owner took off the studio's choice: never chosen for it again until given back. */
  skills_left_out: string[];
  /** The add-ons it uses, by name (types/addon.ts). */
  addons: string[];
  /** The owner's instructions for any of its add-ons, by add-on. Only the owner sees them; others get {}. */
  addon_instructions: Record<string, string>;
  /** What it saved for its later runs, oldest first. Only the owner sees them; others get []. */
  lessons: Lesson[];
  /** Its lead grant: whether it's a lead now, the boards it leads (of its own), what it may do there. */
  lead: boolean;
  lead_boards: string[];
  lead_can: LeadCapability[];
  /** The name of the lead that manages it ("" for none), and who made it ("owner" or a lead's name). */
  led_by: string;
  created_by: string;
}

/** What a lead may be allowed to do, with what each means (backend: assistants/lead_rules.py). */
export const LEAD_CAPABILITIES = {
  create: "add assistants (they arrive paused) on the boards it leads",
  change: "change what they're for: description, manifest, skills",
  give: "change their boards (among those it leads) and add-ons (among its own)",
  triggers: "add, change and remove their triggers",
  runs: "start a run for one, on the launcher",
  pause: "pause and resume them",
  remove: "remove ones it created",
} as const;
export type LeadCapability = keyof typeof LEAD_CAPABILITIES;

/** What can start a run for an assistant on its own: a comment addressed to it, a new entry, a time. */
export type TriggerKind = "mention" | "entry" | "schedule";

/** One condition that starts a run for an assistant, and how it should respond (assistants/triggers.py). */
export interface Trigger {
  id: string;
  assistant: string;
  kind: TriggerKind;
  /** Only on these of its boards; empty: any of them. */
  boards: string[];
  /** For a mention or a new entry: only from these writers ("owner", assistant names); empty: anyone. */
  from_authors: string[];
  /** For a new entry: only with one of these tags; empty: any. */
  tags: string[];
  /** For a schedule: days (0 is Monday) and a time of day, "HH:MM" in UTC. */
  days: number[];
  time: string;
  /** How the assistant should respond, written into the run's task. */
  instructions: string;
  active: boolean;
  last_fired_at: string | null;
  created_at: string;
}

export type TriggerSettings = Omit<Trigger, "id" | "assistant" | "last_fired_at" | "created_at">;
