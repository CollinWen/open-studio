/**
 * AgentCard: one agent as a card in the studio's grid of agents
 * (StudioCard): its name and id, what it's doing now (its live runs'
 * status, or "idle" or "paused"), the boards it's signed on to and when it
 * was last seen, then what it's for. The whole card opens the agent's page
 * (/studio/agents/<id>). A paused agent fades.
 *
 * Used by AgentManager (?view=grid).
 */

import type { Agent } from "../../types/agent";
import type { Run } from "../../types/run";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { describeAgentNow } from "./describeAgentNow";
import { StudioCard } from "./StudioCard";

export function AgentCard({ agent, runs }: { agent: Agent; runs: Run[] }) {
  return (
    <StudioCard
      to={`/studio/agents/${agent.id}`}
      faded={!agent.active}
      title={
        <>
          {agent.name} <span className="quiet">{agent.id}</span>
        </>
      }
    >
      <span>{describeAgentNow(agent, runs)}</span>
      <span className="quiet">
        {agent.boards.join(", ") || "no boards yet"} ·{" "}
        {agent.last_seen_at ? `seen ${formatTimeAgo(agent.last_seen_at)}` : "never seen"}
      </span>
      {agent.description && <span className="entry-card-why">{agent.description}</span>}
    </StudioCard>
  );
}
