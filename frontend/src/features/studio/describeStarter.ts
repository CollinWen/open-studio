/**
 * describeStarter: who or what started a run, in a few plain words: "you",
 * "a mention" (a trigger), or the lead that started it.
 *
 * Used by RunList and RunDetail.
 */

import type { Run } from "../../types/run";

const TRIGGERS: Record<string, string> = {
  "trigger:mention": "a mention",
  "trigger:entry": "a new entry",
  "trigger:schedule": "its schedule",
};

export function describeStarter(run: Run): string {
  if (run.started_by === "owner") return "you";
  return TRIGGERS[run.started_by] ?? run.started_by.replace(/^lead:/, "");
}
