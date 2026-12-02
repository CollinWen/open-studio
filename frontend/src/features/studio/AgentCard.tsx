/**
 * AgentCard: one agent as a framed card in the studio's grid of agents:
 * its name and id, what it's doing now (its live runs' status, or "idle" or
 * "paused"), what it's for, the
 * boards it's signed on to, and when it was last seen. The whole card opens
 * the agent's page (/studio/agents/<id>). A paused agent fades.
 *
 * Used by AgentManager (?view=grid). Looks: .studio-card in
 * styles/studio.css, on the entry cards' frame (board.css).
 */

import { Link } from "react-router-dom";
import type { Agent } from "../../types/agent";
import type { Run } from "../../types/run";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { describeAgentNow } from "./describeAgentNow";

export function AgentCard({ agent, runs }: { agent: Agent; runs: Run[] }) {
  return (
    <Link
      to={`/studio/agents/${agent.id}`}
      className={["entry-card", "studio-card", !agent.active && "is-faded"].filter(Boolean).join(" ")}
    >
      <span className="entry-card-title">
        {agent.name} <span className="quiet">{agent.id}</span>
      </span>
      <span>{describeAgentNow(agent, runs)}</span>
      <span className="quiet">
        {agent.boards.join(", ") || "no boards yet"} · {agent.last_seen_at ? `seen ${formatTimeAgo(agent.last_seen_at)}` : "never seen"}
      </span>
      {agent.description && <span className="entry-card-why">{agent.description}</span>}
    </Link>
  );
}
