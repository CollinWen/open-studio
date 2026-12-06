/**
 * describeTrigger: one trigger as a plain sentence of when it starts a run,
 * for the assistant's list of triggers: "when mentioned by you or critic, on os",
 * "when an entry tagged bread is added, on any of its boards", "Mon, Fri at
 * 09:00 UTC". DAY_NAMES are the week's days as the backend counts them (0 is
 * Monday).
 *
 * Used by TriggerList and TriggerForm.
 */

import type { Trigger, TriggerKind } from "../../types/assistant";

export const DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

/** Each kind of trigger, said as when. */
export const TRIGGER_KINDS: [TriggerKind, string][] = [
  ["mention", "when mentioned"],
  ["entry", "on a new entry"],
  ["schedule", "on a schedule"],
];

export function describeTriggerWhen(trigger: Trigger): string {
  if (trigger.kind === "schedule") {
    return `${trigger.days.map((day) => DAY_NAMES[day]).join(", ")} at ${trigger.time} UTC`;
  }
  const from = trigger.from_authors.length
    ? ` by ${trigger.from_authors.map((author) => (author === "owner" ? "you" : author)).join(" or ")}`
    : "";
  if (trigger.kind === "mention") return `when mentioned${from}`;
  const tagged = trigger.tags.length ? ` tagged ${trigger.tags.join(" or ")}` : "";
  return `when an entry${tagged} is added${from}`;
}

export function describeTriggerWhere(trigger: Trigger): string {
  return trigger.boards.length ? trigger.boards.join(", ") : "any of its boards";
}
