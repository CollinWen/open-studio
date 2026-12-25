/**
 * AssistantPeek: whatever names an assistant (its tag, an "@name"), with a
 * small framed card of paper under it while it's pointed at or focused: its
 * glyph and name, whether it's running and on what, what it's for, its boards
 * and its team. It opens under the words, or over them near the foot of
 * the screen, and goes when the pointer leaves or anything scrolls. The card
 * is drawn on the page itself, not inside the words, so a faded row doesn't
 * fade it and a scrolling thread doesn't cut it off.
 *
 * Used by AssistantTag and MentionTag. Looks: .assistant-peek in
 * styles/assistants.css.
 */

import { useEffect, useId, useState, type CSSProperties, type ReactNode, type SyntheticEvent } from "react";
import { createPortal } from "react-dom";
import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { AssistantGlyph } from "../glyphs/AssistantGlyph";
import { assistantNow, describePhase } from "./assistantNow";
import { RunStateMark } from "./RunStateMark";

interface Props {
  assistant: Assistant;
  /** Every assistant, for its glyph's family and its team. */
  assistants: Assistant[];
  runs: Run[];
  className?: string;
  children: ReactNode;
}

// Room the card wants below the words before it opens above instead, in lines,
// and across before it moves left (a little over --peek-width), in pixels.
const CARD_LINES = 11;
const CARD_ACROSS = 320;

export function AssistantPeek({ assistant, assistants, runs, className, children }: Props) {
  const cardId = useId();
  const [place, setPlace] = useState<CSSProperties | null>(null);
  useEffect(() => {
    if (!place) return;
    const hide = () => setPlace(null);
    window.addEventListener("scroll", hide, true);
    return () => window.removeEventListener("scroll", hide, true);
  }, [place]);

  const show = (event: SyntheticEvent<HTMLElement>) => setPlace(placeCardBy(event.currentTarget));
  const hide = () => setPlace(null);

  return (
    <span
      className={className}
      aria-describedby={place ? cardId : undefined}
      onMouseEnter={show}
      onMouseLeave={hide}
      onFocus={show}
      onBlur={hide}
    >
      {children}
      {place &&
        createPortal(
          <PeekCard id={cardId} place={place} assistant={assistant} assistants={assistants} runs={runs} />,
          document.body,
        )}
    </span>
  );
}

function PeekCard({ id, place, assistant, assistants, runs }: Omit<Props, "children"> & { id: string; place: CSSProperties }) {
  const now = assistantNow(assistant, runs);
  const leading = assistants.filter((one) => one.led_by === assistant.name).length;
  const facts = [
    assistant.boards.length ? assistant.boards.join(", ") : "no boards yet",
    assistant.lead && (leading ? `leads ${leading}` : "lead"),
    assistant.led_by && `led by ${assistant.led_by}`,
  ].filter(Boolean);
  return (
    <span className="assistant-peek" role="tooltip" id={id} style={place}>
      <span className="assistant-peek-head">
        <AssistantGlyph assistant={assistant} assistants={assistants} pixels={40} />
        <span>
          <span className="assistant-peek-name">
            {assistant.name} <span className="quiet">{assistant.id}</span>
          </span>
          <RunStateMark phase={now.phase}>{describePhase(now)}</RunStateMark>
        </span>
      </span>
      {now.line && <span className={now.going ? "assistant-peek-text" : "quiet"}>{now.line}</span>}
      {assistant.description && <span className="assistant-peek-text is-about">{assistant.description}</span>}
      <span className="quiet">{facts.join(" · ")}</span>
    </span>
  );
}

/** Where the card goes on the screen: under the words, or over them when the screen ends first. */
function placeCardBy(words: HTMLElement): CSSProperties {
  const box = words.getBoundingClientRect();
  const line = parseFloat(getComputedStyle(words).lineHeight) || 20;
  const left = Math.max(0, Math.min(box.left, window.innerWidth - CARD_ACROSS));
  return box.bottom + CARD_LINES * line > window.innerHeight
    ? { left, bottom: window.innerHeight - box.top }
    : { left, top: box.bottom };
}
