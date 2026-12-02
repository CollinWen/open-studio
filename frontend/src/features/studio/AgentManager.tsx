/**
 * AgentManager: the studio's "agents". The control band holds rows or grid
 * (StudioViewChoice), "add agent" and "agents.yaml" (every agent's setup as
 * one file to download, no tokens). Below, every agent, as rows of a Ledger
 * (its name and id with what it's for, what it's doing now, the boards it's
 * signed on to, when it was last seen) or, with ?view=grid, framed cards
 * (AgentCard). Each opens the agent's own page (/studio/agents/<id>,
 * AgentDetail), where it's changed, paused, issued tokens and its runs and
 * comments are. A paused agent fades.
 *
 * Adding an agent opens AgentForm in a window (?add-agent, AgentWindows).
 * Used by StudioPage, which loads the agents, boards and add-ons.
 */

import { useState } from "react";
import { fetchAgentsYaml } from "../../api/agentsApi";
import { ControlBand } from "../../components/ControlBand";
import { Icon } from "../../components/Icon";
import { LabelRow } from "../../components/LabelRow";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import type { Addon } from "../../types/addon";
import type { Agent } from "../../types/agent";
import type { Run } from "../../types/run";
import { describeAgentNow } from "./describeAgentNow";
import type { Board } from "../../types/entry";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { AgentCard } from "./AgentCard";
import { AgentWindows } from "./AgentWindows";
import { downloadText } from "./downloadText";
import { StudioViewChoice, useStudioView } from "./StudioViewChoice";
import { useAgentWindowParam } from "./useAgentWindowParam";

interface Props {
  agents: Agent[];
  boards: Board[];
  addons: Addon[];
  runs: Run[];
  onChanged: () => void;
}

const COLUMNS = [
  { label: "agent", span: 3 },
  { label: "doing now", span: 5 },
  { label: "boards", span: 2 },
  { label: "last seen", span: 2 },
];

export function AgentManager({ agents, boards, addons, runs, onChanged }: Props) {
  const windows = useAgentWindowParam();
  const view = useStudioView();
  const [message, setMessage] = useState("");

  const downloadYaml = () =>
    fetchAgentsYaml()
      .then((text) => downloadText("agents.yaml", text))
      .then(() => setMessage(""))
      .catch((error) => setMessage(error instanceof Error ? error.message : String(error)));

  return (
    <>
      <ControlBand
        label="Agents"
        controls={
          <div className="browse-controls">
            <StudioViewChoice />
            <button type="button" className="square quiet" onClick={windows.openNewAgent}>
              <Icon name="plus" /> add agent
            </button>
            <button type="button" className="square quiet" onClick={downloadYaml}>
              agents.yaml
            </button>
            {message && <span>{message}</span>}
          </div>
        }
      />
      <LabelRow wide>
        {agents.length === 0 && <p className="quiet">No agents yet.</p>}
        {view === "grid" && (
          <div className="entry-grid studio-cards">
            {agents.map((agent) => (
              <AgentCard key={agent.id} agent={agent} runs={runs} />
            ))}
          </div>
        )}
        {view === "rows" && agents.length > 0 && (
          <Ledger columns={COLUMNS}>
            {agents.map((agent) => (
              <LedgerRow
                key={agent.id}
                to={`/studio/agents/${agent.id}`}
                className={agent.active ? undefined : "is-faded"}
                cells={[
                  <>
                    {agent.name} <span className="quiet">{agent.id}</span>
                  </>,
                  describeAgentNow(agent, runs),
                  <span className="quiet">{agent.boards.join(", ") || "none yet"}</span>,
                  <span className="quiet">{agent.last_seen_at ? formatTimeAgo(agent.last_seen_at) : "never seen"}</span>,
                ]}
              />
            ))}
          </Ledger>
        )}
      </LabelRow>
      <AgentWindows agents={agents} boards={boards} addons={addons} onChanged={onChanged} />
    </>
  );
}
