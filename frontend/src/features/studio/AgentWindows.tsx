/**
 * AgentWindows: the studio's agent windows, each a PaperWindow opened from
 * the URL (useAgentWindowParam), so each can be linked to:
 *
 *   ?add-agent          add an agent (AgentForm)
 *   ?agent=<name>       change one (AgentForm)
 *   ?agents-md=<name>   what its runs get from all of it (AgentsMdView)
 *   ?issue=<name>       issue it a token (TokenForm); once issued, the same
 *                       window shows the token once (TokenNotice), and
 *                       closing it forgets the token
 *
 * Used by AgentManager (adding) and AgentDetail (everything else), which
 * load the agents, boards and add-ons.
 */

import { useState } from "react";
import { PaperWindow } from "../../components/PaperWindow";
import type { Addon } from "../../types/addon";
import type { Agent } from "../../types/agent";
import type { Board } from "../../types/entry";
import type { RunKit } from "../../types/run";
import { AgentForm } from "./AgentForm";
import { AgentsMdView } from "./AgentsMdView";
import { TokenForm } from "./TokenForm";
import { TokenNotice } from "./TokenNotice";
import { useAgentWindowParam } from "./useAgentWindowParam";

interface Props {
  agents: Agent[];
  boards: Board[];
  addons: Addon[];
  onChanged: () => void;
}

export function AgentWindows({ agents, boards, addons, onChanged }: Props) {
  const windows = useAgentWindowParam();
  const [issued, setIssued] = useState<RunKit | null>(null);
  const editing = agents.find((agent) => agent.name === windows.editingAgent) ?? null;
  const issuingTo = agents.find((agent) => agent.name === windows.issuingFor) ?? null;

  const saved = () => {
    windows.closeAgentWindows();
    onChanged();
  };

  return (
    <>
      <PaperWindow
        open={windows.isAddingAgent || editing !== null}
        title={editing ? `Change ${editing.name} (${editing.id})` : "Add an agent"}
        onClose={windows.closeAgentWindows}
      >
        {(windows.isAddingAgent || editing) && (
          <AgentForm
            key={editing?.name ?? "new"}
            agent={editing}
            boards={boards}
            addons={addons}
            onSaved={saved}
            onCancel={windows.closeAgentWindows}
          />
        )}
      </PaperWindow>

      <PaperWindow
        open={windows.readingAgentsMd !== null}
        title={`What ${windows.readingAgentsMd ?? ""}'s runs get: AGENTS.md, from its settings as saved`}
        onClose={windows.closeAgentWindows}
      >
        {windows.readingAgentsMd && (
          <AgentsMdView
            key={windows.readingAgentsMd}
            agent={windows.readingAgentsMd}
            onDone={windows.closeAgentWindows}
          />
        )}
      </PaperWindow>

      <PaperWindow
        open={issuingTo !== null}
        title={issued ? "Token, shown once" : `Issue ${issuingTo?.name ?? ""} a token`}
        onClose={windows.closeAgentWindows}
        onClosed={() => setIssued(null)}
      >
        {issued ? (
          <TokenNotice kit={issued} onDone={windows.closeAgentWindows} />
        ) : (
          issuingTo && (
            <TokenForm
              key={issuingTo.name}
              agent={issuingTo}
              onIssued={(kit) => {
                setIssued(kit);
                onChanged();
              }}
              onCancel={windows.closeAgentWindows}
            />
          )
        )}
      </PaperWindow>
    </>
  );
}
