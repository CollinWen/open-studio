/**
 * AssistantTag: an assistant by its glyph and name, a link to its page,
 * the same everywhere the studio names one. While it's running, a soft wash
 * of the accent breathes slowly behind the name, so whoever is at work stands
 * out as you look down a page. Pointed at, a card says more (AssistantPeek).
 *
 * Used by the studio's assistants, teams, runs and a run's page. An "@name"
 * inside running text is MentionTag. Looks: .assistant-tag in
 * styles/assistants.css.
 */

import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { AssistantGlyph } from "../glyphs/AssistantGlyph";
import { AssistantPeek } from "./AssistantPeek";
import { assistantNow } from "./assistantNow";

interface Props {
  assistant: Assistant;
  assistants: Assistant[];
  runs: Run[];
  /** Two lines high, with a second line of words under the name; otherwise one line. */
  large?: boolean;
  /** Whether to wash its name as running, when the row is about one run rather than the assistant. */
  running?: boolean;
  children?: ReactNode;
}

export function AssistantTag({ assistant, assistants, runs, large = false, running, children }: Props) {
  const washed = running ?? assistantNow(assistant, runs).phase === "running";
  return (
    <span className={large ? "assistant-tag is-large" : "assistant-tag"}>
      <AssistantPeek assistant={assistant} assistants={assistants} runs={runs}>
        <Link to={`/studio/assistants/${assistant.id}`} className="assistant-tag-link">
          <AssistantGlyph assistant={assistant} assistants={assistants} pixels={large ? 40 : 20} />
          <span className={washed ? "assistant-tag-name is-running" : "assistant-tag-name"}>{assistant.name}</span>
        </Link>
      </AssistantPeek>
      {children && <span className="assistant-tag-under quiet">{children}</span>}
    </span>
  );
}
