/**
 * AssistantWindows: the studio's assistant windows, each a PaperWindow opened from
 * the URL (useAssistantWindowParam), so each can be linked to:
 *
 *   ?add-assistant          add an assistant (AssistantForm)
 *   ?assistant=<name>       change one (AssistantForm)
 *   ?agents-md=<name>   what its runs get from all of it (AgentsMdView)
 *   ?issue=<name>       start a run for it (TokenForm): on the launcher, or
 *                       by hand with a token; once started, the same window
 *                       shows the token once (TokenNotice), and closing it
 *                       forgets the token
 *   ?add-trigger        add a trigger to the assistant whose page it is (TriggerForm)
 *   ?trigger=<id>       change one of its triggers (TriggerForm)
 *
 * Used by AssistantManager (adding) and AssistantDetail (everything else), which
 * load the assistants, boards and add-ons.
 */

import { useState } from "react";
import { PaperWindow } from "../../components/PaperWindow";
import type { Addon } from "../../types/addon";
import type { Assistant, Trigger } from "../../types/assistant";
import type { Board } from "../../types/entry";
import type { RunKit } from "../../types/run";
import { AssistantForm } from "./AssistantForm";
import { AgentsMdView } from "./AgentsMdView";
import { TokenForm } from "./TokenForm";
import { TokenNotice } from "./TokenNotice";
import { TriggerForm } from "./TriggerForm";
import { useAssistantWindowParam } from "./useAssistantWindowParam";

interface Props {
  assistants: Assistant[];
  boards: Board[];
  addons: Addon[];
  onChanged: () => void;
  /** On an assistant's page: that assistant and its triggers, for the trigger windows. */
  pageAssistant?: Assistant;
  triggers?: Trigger[];
  onTriggersChanged?: () => void;
}

export function AssistantWindows({ assistants, boards, addons, onChanged, pageAssistant, triggers = [], onTriggersChanged }: Props) {
  const windows = useAssistantWindowParam();
  const [issued, setIssued] = useState<RunKit | null>(null);
  const editing = assistants.find((assistant) => assistant.name === windows.editingAssistant) ?? null;
  const issuingTo = assistants.find((assistant) => assistant.name === windows.issuingFor) ?? null;
  const editingTrigger = triggers.find((trigger) => trigger.id === windows.editingTrigger) ?? null;
  const triggerOpen = pageAssistant !== undefined && (windows.isAddingTrigger || editingTrigger !== null);

  const triggerSaved = () => {
    windows.closeAssistantWindows();
    onTriggersChanged?.();
  };

  const saved = () => {
    windows.closeAssistantWindows();
    onChanged();
  };

  return (
    <>
      <PaperWindow
        open={windows.isAddingAssistant || editing !== null}
        title={editing ? `Change ${editing.name} (${editing.id})` : "Add an assistant"}
        onClose={windows.closeAssistantWindows}
      >
        {(windows.isAddingAssistant || editing) && (
          <AssistantForm
            key={editing?.name ?? "new"}
            assistant={editing}
            boards={boards}
            addons={addons}
            onSaved={saved}
            onCancel={windows.closeAssistantWindows}
          />
        )}
      </PaperWindow>

      <PaperWindow
        open={windows.readingAgentsMd !== null}
        title={`What ${windows.readingAgentsMd ?? ""}'s runs get: AGENTS.md, from its settings as saved`}
        onClose={windows.closeAssistantWindows}
      >
        {windows.readingAgentsMd && (
          <AgentsMdView
            key={windows.readingAgentsMd}
            assistant={windows.readingAgentsMd}
            onDone={windows.closeAssistantWindows}
          />
        )}
      </PaperWindow>

      <PaperWindow
        open={issuingTo !== null}
        title={issued ? "Run started: its token, shown once" : `Start a run for ${issuingTo?.name ?? ""}`}
        onClose={windows.closeAssistantWindows}
        onClosed={() => setIssued(null)}
      >
        {issued ? (
          <TokenNotice kit={issued} onDone={windows.closeAssistantWindows} />
        ) : (
          issuingTo && (
            <TokenForm
              key={issuingTo.name}
              assistant={issuingTo}
              onIssued={(kit) => {
                setIssued(kit);
                onChanged();
              }}
              onCancel={windows.closeAssistantWindows}
            />
          )
        )}
      </PaperWindow>

      <PaperWindow
        open={triggerOpen}
        title={editingTrigger ? `Change a trigger of ${pageAssistant?.name ?? ""}` : `Add a trigger to ${pageAssistant?.name ?? ""}`}
        onClose={windows.closeAssistantWindows}
      >
        {triggerOpen && pageAssistant && (
          <TriggerForm
            key={editingTrigger?.id ?? "new"}
            assistant={pageAssistant}
            trigger={editingTrigger}
            assistants={assistants}
            onSaved={triggerSaved}
            onCancel={windows.closeAssistantWindows}
          />
        )}
      </PaperWindow>
    </>
  );
}
