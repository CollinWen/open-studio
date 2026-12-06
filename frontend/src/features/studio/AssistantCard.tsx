/**
 * AssistantCard: one assistant as a card in the studio's grid of assistants
 * (StudioCard): its name and id, what it's doing now (its live runs'
 * status, or "idle" or "paused"), the boards it's signed on to and when it
 * was last seen, then what it's for. The whole card opens the assistant's page
 * (/studio/assistants/<id>). A paused assistant fades.
 *
 * Used by AssistantManager (?view=grid).
 */

import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { describeAssistantNow } from "./describeAssistantNow";
import { StudioCard } from "./StudioCard";

export function AssistantCard({ assistant, runs }: { assistant: Assistant; runs: Run[] }) {
  return (
    <StudioCard
      to={`/studio/assistants/${assistant.id}`}
      faded={!assistant.active}
      title={
        <>
          {assistant.name} <span className="quiet">{assistant.id}</span>
        </>
      }
    >
      <span>{describeAssistantNow(assistant, runs)}</span>
      <span className="quiet">
        {assistant.boards.join(", ") || "no boards yet"} ·{" "}
        {assistant.last_seen_at ? `seen ${formatTimeAgo(assistant.last_seen_at)}` : "never seen"}
      </span>
      {assistant.description && <span className="entry-card-why">{assistant.description}</span>}
    </StudioCard>
  );
}
