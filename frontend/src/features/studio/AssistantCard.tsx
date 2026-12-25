/**
 * AssistantCard: one assistant as a card in the studio's grid of assistants
 * (StudioCard): its glyph over its name (washed in the accent while it's
 * running), its phase and what it's doing or when it was last seen, the boards
 * it's signed on to and who leads it, then what it's for. The whole card opens the assistant's page
 * (/studio/assistants/<id>). A paused assistant fades.
 *
 * Used by AssistantManager (?view=grid).
 */

import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { AssistantGlyph } from "../glyphs/AssistantGlyph";
import { assistantNow, describePhase } from "../entries/assistantNow";
import { RunStateMark } from "../entries/RunStateMark";
import { StudioCard } from "./StudioCard";

interface Props {
  assistant: Assistant;
  /** Every assistant, so its glyph can find its lead's. */
  assistants: Assistant[];
  runs: Run[];
}

export function AssistantCard({ assistant, assistants, runs }: Props) {
  const now = assistantNow(assistant, runs);
  return (
    <StudioCard
      to={`/studio/assistants/${assistant.id}`}
      faded={!assistant.active}
      title={
        <>
          <AssistantGlyph assistant={assistant} assistants={assistants} pixels={40} className="studio-card-glyph" />
          <span className={now.phase === "running" ? "assistant-tag-name is-running" : "assistant-tag-name"}>{assistant.name}</span>
        </>
      }
    >
      <span>
        <RunStateMark phase={now.phase}>{describePhase(now)}</RunStateMark>
      </span>
      {now.line && <span className={now.going ? undefined : "quiet"}>{now.line}</span>}
      <span className="quiet">
        {assistant.boards.join(", ") || "no boards yet"}
        {assistant.lead && " · lead"}
        {assistant.led_by && ` · led by ${assistant.led_by}`}
      </span>
      {assistant.description && <span className="entry-card-why">{assistant.description}</span>}
    </StudioCard>
  );
}
