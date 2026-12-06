/**
 * describeRunState: a run's state in a few plain words, with how long ago:
 * "starting", "working, active 2 h ago", "done 5 min ago", "ran out 3 days
 * ago".
 * When a running one ends is on its own page (RunDetail).
 *
 * Used by RunList, RunCard, RunDetail and AssistantDetail.
 */

import type { Run } from "../../types/run";
import { formatTimeAgo } from "../entries/formatTimeAgo";

export function describeRunState(run: Run, now = Date.now()): string {
  if (run.state === "done" && run.finished_at) return `done ${formatTimeAgo(run.finished_at, now)}`;
  if (run.state === "expired") return `ran out ${formatTimeAgo(run.expires_at, now)}`;
  if (run.state === "starting") return "starting";
  return `working, active ${formatTimeAgo(run.last_active_at, now)}`;
}

/** Whether its token still works. */
export function isLive(run: Run): boolean {
  return run.state === "starting" || run.state === "working";
}

/** What a run did, counted: "3 entries · 2 comments · 1 plan", or "nothing yet". */
export function describeRunWork(run: Run): string {
  const counted: [number, string, string][] = [
    [run.added.length, "entry", "entries"],
    [run.comments, "comment", "comments"],
    [run.plans, "plan", "plans"],
  ];
  const words = counted.filter(([count]) => count > 0).map(([count, one, many]) => `${count} ${count === 1 ? one : many}`);
  return words.join(" · ") || "nothing yet";
}
