/**
 * assistantNow: what an assistant is doing now, from its open runs: a phase
 * (runPhase's words, or "paused" or "idle") and a line saying more: the
 * running one's status, or when it was last heard from. An assistant has no
 * status of its own: each run keeps one.
 *
 * Used by AssistantTag and its card (AssistantPeek), and the studio's
 * assistants list, cards and pages.
 */

import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { formatTimeAgo } from "./formatTimeAgo";
import { isGoing, isLive, runPhase, type RunPhase } from "./runPhase";

export interface AssistantNow {
  phase: RunPhase | "paused" | "idle";
  /** What it's doing, or when it was last seen. */
  line: string;
  /** How many of its runs are going. */
  going: number;
}

/** Its runs whose tokens still work, those going first. */
export function liveRunsOf(assistant: Assistant, runs: Run[]): Run[] {
  const live = runs.filter((run) => run.assistant_id === assistant.id && isLive(run));
  return [...live.filter(isGoing), ...live.filter((run) => !isGoing(run))];
}

export function assistantNow(assistant: Assistant, runs: Run[]): AssistantNow {
  const seen = assistant.last_seen_at ? `last seen ${formatTimeAgo(assistant.last_seen_at)}` : "never seen";
  if (!assistant.active) return { phase: "paused", line: seen, going: 0 };
  const going = liveRunsOf(assistant, runs).filter(isGoing);
  if (going.length === 0) return { phase: "idle", line: seen, going: 0 };
  const phase = runPhase(going[0]);
  const status = going.find((run) => run.status)?.status;
  return { phase, line: status || (phase === "running" ? "no status yet" : ""), going: going.length };
}

/** The phase in words, with how many when it's more than one run: "running", "running ×2". */
export function describePhase(now: AssistantNow): string {
  return now.going > 1 ? `${now.phase} ×${now.going}` : now.phase;
}
