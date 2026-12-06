/**
 * describeAssistantNow: what an assistant is doing now, from its live runs, in a few
 * plain words: "paused", "idle" (no run working), the one running run's
 * status ("reading folding papers", or "starting"), or "2 running: …" with
 * the newest's status. An assistant has no status of its own: each run keeps one.
 *
 * Used by AssistantManager, AssistantCard and AssistantDetail.
 */

import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { isLive } from "./describeRunState";

export function liveRunsOf(assistant: Assistant, runs: Run[]): Run[] {
  return runs.filter((run) => run.assistant_id === assistant.id && isLive(run));
}

export function describeAssistantNow(assistant: Assistant, runs: Run[]): string {
  if (!assistant.active) return "paused";
  const live = liveRunsOf(assistant, runs);
  if (live.length === 0) return "idle";
  const newest = live[0].status || (live[0].state === "starting" ? "starting" : "no status yet");
  return live.length === 1 ? newest : `${live.length} running: ${newest}`;
}
