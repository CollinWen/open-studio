/**
 * describeAgentNow: what an agent is doing now, from its live runs, in a few
 * plain words: "paused", "idle" (no run working), the one running run's
 * status ("reading folding papers", or "starting"), or "2 running: …" with
 * the newest's status. An agent has no status of its own: each run keeps one.
 *
 * Used by AgentManager, AgentCard and AgentDetail.
 */

import type { Agent } from "../../types/agent";
import type { Run } from "../../types/run";
import { isLive } from "./describeRunState";

export function liveRunsOf(agent: Agent, runs: Run[]): Run[] {
  return runs.filter((run) => run.agent_id === agent.id && isLive(run));
}

export function describeAgentNow(agent: Agent, runs: Run[]): string {
  if (!agent.active) return "paused";
  const live = liveRunsOf(agent, runs);
  if (live.length === 0) return "idle";
  const newest = live[0].status || (live[0].state === "starting" ? "starting" : "no status yet");
  return live.length === 1 ? newest : `${live.length} running: ${newest}`;
}
