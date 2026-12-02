/**
 * AgentWindows: the studio's agent windows, each a PaperWindow opened from
 * the URL (useAgentWindowParam), so each can be linked to:
 *
 *   ?add-agent          add an agent (AgentForm)
 *   ?agent=<name>       change one (AgentForm)
 *   ?agents-md=<name>   what its runs get from all of it (AgentsMdView)
 *   ?issue=<name>       start a run for it (TokenForm): on the launcher, or
 *                       by hand with a token; once started, the same window
 *                       shows the token once (TokenNotice), and closing it
 *                       forgets the token
 *   ?add-trigger        add a trigger to the agent whose page it is (TriggerForm)
 *   ?trigger=<id>       change one of its triggers (TriggerForm)
 *
 * Used by AgentManager (adding) and AgentDetail (everything else), which
 * load the agents, boards and add-ons.
 */

import { useState } from "react";
import { PaperWindow } from "../../components/PaperWindow";
import type { Addon } from "../../types/addon";
import type { Agent, Trigger } from "../../types/agent";
import type { Board } from "../../types/entry";
import type { RunKit } from "../../types/run";
import { AgentForm } from "./AgentForm";
import { AgentsMdView } from "./AgentsMdView";
import { TokenForm } from "./TokenForm";
import { TokenNotice } from "./TokenNotice";
import { TriggerForm } from "./TriggerForm";
import { useAgentWindowParam } from "./useAgentWindowParam";

interface Props {
  agents: Agent[];
  boards: Board[];
  addons: Addon[];
  onChanged: () => void;
  /** On an agent's page: that agent and its triggers, for the trigger windows. */
  pageAgent?: Agent;
  triggers?: Trigger[];
  onTriggersChanged?: () => void;
}

export function AgentWindows({ agents, boards, addons, onChanged, pageAgent, triggers = [], onTriggersChanged }: Props) {
  const windows = useAgentWindowParam();
  const [issued, setIssued] = useState<RunKit | null>(null);
  const editing = agents.find((agent) => agent.name === windows.editingAgent) ?? null;
  const issuingTo = agents.find((agent) => agent.name === windows.issuingFor) ?? null;
  const editingTrigger = triggers.find((trigger) => trigger.id === windows.editingTrigger) ?? null;
  const triggerOpen = pageAgent !== undefined && (windows.isAddingTrigger || editingTrigger !== null);

  const triggerSaved = () => {
    windows.closeAgentWindows();
    onTriggersChanged?.();
  };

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
        title={issued ? "Run started: its token, shown once" : `Start a run for ${issuingTo?.name ?? ""}`}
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

      <PaperWindow
        open={triggerOpen}
        title={editingTrigger ? `Change a trigger of ${pageAgent?.name ?? ""}` : `Add a trigger to ${pageAgent?.name ?? ""}`}
        onClose={windows.closeAgentWindows}
      >
        {triggerOpen && pageAgent && (
          <TriggerForm
            key={editingTrigger?.id ?? "new"}
            agent={pageAgent}
            trigger={editingTrigger}
            agents={agents}
            onSaved={triggerSaved}
            onCancel={windows.closeAgentWindows}
          />
        )}
      </PaperWindow>
    </>
  );
}
