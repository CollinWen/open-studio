/**
 * runPhase: where a run really is, in one word, for the owner to scan. The
 * studio's own state (types/run.ts) only says whether a token still works, so
 * a run nobody has touched for days would read as working; this also looks at
 * when it last called in and at how its sandbox ended:
 *
 *   starting        issued, nothing heard yet
 *   running         working: it called the studio in the last QUIET_AFTER minutes
 *   quiet           still open, but not heard from for longer than that
 *   didn't start    the studio couldn't start its sandbox, or its add-ons can't work there
 *   stopped early   its sandbox ended before the assistant finished the run
 *   done            finished
 *   ran out         its time ran out first
 *
 * Used wherever a run or an assistant is shown (RunStateMark, assistantNow,
 * the studio's runs lists and pages).
 */

import type { Run } from "../../types/run";
import { formatTimeAgo, parseServerTime } from "./formatTimeAgo";

export type RunPhase = "starting" | "running" | "quiet" | "didn't start" | "stopped early" | "done" | "ran out";

// The backend notes a run's calls once a minute, and a long think or build can go some minutes without one.
const QUIET_AFTER = 15 * 60_000;
// How sandbox/start-run.sh begins the status it leaves when a sandbox ends before its run is finished.
const SANDBOX_STOPPED = "sandbox stopped";

export function runPhase(run: Run, now = Date.now()): RunPhase {
  // First: a trigger's run whose add-ons can't work is ended without ever starting.
  if (!run.started_at && run.launched_on.startsWith("failed")) return "didn't start";
  if (run.state === "done") return "done";
  if (run.status.startsWith(SANDBOX_STOPPED)) return "stopped early";
  if (run.state === "expired") return "ran out";
  // A token issued and never used is no more "starting" after a while than an unheard one is running.
  if (now - parseServerTime(run.last_active_at).getTime() >= QUIET_AFTER) return "quiet";
  return run.state === "starting" ? "starting" : "running";
}

/** Working, or about to: what the owner may want to watch. */
export function isGoing(run: Run): boolean {
  const phase = runPhase(run);
  return phase === "running" || phase === "starting";
}

/** Whether its token still works. */
export function isLive(run: Run): boolean {
  return run.state === "starting" || run.state === "working";
}

/** When it ended, or (still open) last did anything. */
export function lastMoment(run: Run): string {
  if (run.finished_at) return run.finished_at;
  return runPhase(run) === "ran out" ? run.expires_at : run.last_active_at;
}

/** The moment that matters for its phase: "active just now", "last heard 5 days ago", "2 h ago". */
export function describeRunMoment(run: Run): string {
  const ago = formatTimeAgo(lastMoment(run));
  const phase = runPhase(run);
  if (phase === "running") return `active ${ago}`;
  if (isLive(run) && !run.started_at) return `issued ${ago}`;
  return phase === "quiet" ? `last heard ${ago}` : ago;
}

/** How long it took ("12 min"), or how long its token has left ("3 h left"). */
export function describeRunLength(run: Run, now = Date.now()): string {
  if (isLive(run) && runPhase(run) !== "stopped early") {
    return `${formatSpan(parseServerTime(run.expires_at).getTime() - now)} left`;
  }
  const from = parseServerTime(run.started_at ?? run.created_at).getTime();
  return run.started_at ? `took ${formatSpan(parseServerTime(lastMoment(run)).getTime() - from)}` : "";
}

function formatSpan(milliseconds: number): string {
  const minutes = Math.max(1, Math.round(milliseconds / 60_000));
  if (minutes < 60) return `${minutes} min`;
  const hours = Math.round(minutes / 60);
  return hours < 48 ? `${hours} h` : `${Math.round(hours / 24)} days`;
}
