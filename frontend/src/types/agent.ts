/**
 * Agent data shapes, matching backend/app/features/agents/schemas.py.
 */

export interface Agent {
  name: string;
  /** Its own short id, shown beside its name and never changed; a later agent given the same name gets another. */
  id: string;
  /** One line on what it's for, for the agent lists. */
  description: string;
  /** Its standing job, written into every run's prompt: objective, focus, which tools for what, what it hands back. */
  manifest: string;
  /** A paused agent can read, but not add or log anything. */
  active: boolean;
  /** One line the agent sets on itself: what it's doing now. */
  status: string;
  last_seen_at: string | null;
  created_at: string;
  /** Boards it's signed on to. */
  boards: string[];
  /** Skills it works with, by name (folders in the agent resources). */
  skills: string[];
  /** The add-ons it uses, by name (types/addon.ts). */
  addons: string[];
  /** The owner's instructions for any of its add-ons, by add-on. Only the owner sees them; others get {}. */
  addon_instructions: Record<string, string>;
  /** What starts a run for it on its own: a comment addressed to it, a new entry on its boards. */
  wake_on: WakeOn[];
  /** With "entry": only new entries with one of these tags; empty: any. */
  wake_tags: string[];
}

export type WakeOn = "mention" | "entry";
