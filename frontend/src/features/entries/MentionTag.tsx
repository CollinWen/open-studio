/**
 * MentionTag: an "@name" in a comment or a run's note, drawn so it stands
 * out from the words around it: in the accent, a link to the assistant's
 * own page (/studio/assistants/<id>). Pointed at or focused, a small framed
 * card under it (over it, near the foot of the screen) says who that is
 * (name and id, what it's for, its boards, paused or lead), so you can tell
 * without leaving the thread. The card is placed on the screen, not in the
 * text, so a thread that scrolls on its own doesn't cut it off; it goes
 * away when anything scrolls. "@owner" is
 * marked the same but goes nowhere (it's you). A name that's no assistant
 * stays plain text.
 *
 * Given to PlainText (its renderMention) by EntryComments and RunDetail,
 * with the assistants from useAssistantDirectory. Looks: .mention-tag and
 * .mention-card in styles/comments.css.
 */

import { useEffect, useId, useState, type CSSProperties, type SyntheticEvent } from "react";
import { Link } from "react-router-dom";
import type { Assistant } from "../../types/assistant";

interface Props {
  name: string;
  assistants: Assistant[];
}

// Room the card wants below the tag before it opens above instead, in lines,
// and across before it moves left (a little over --mention-card-width), in pixels.
const CARD_LINES = 7;
const CARD_ACROSS = 300;

export function MentionTag({ name, assistants }: Props) {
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

  if (name === "owner") return <span className="mention-tag" title="you">@owner</span>;
  const assistant = assistants.find((candidate) => candidate.name === name);
  if (!assistant) return <>@{name}</>;

  const facts = [
    assistant.boards.length ? assistant.boards.join(", ") : "no boards yet",
    !assistant.active && "paused",
    assistant.lead && "lead",
    assistant.led_by && `led by ${assistant.led_by}`,
  ].filter(Boolean);

  return (
    <span className="mention">
      <Link
        to={`/studio/assistants/${assistant.id}`}
        className="mention-tag"
        aria-describedby={cardId}
        onMouseEnter={show}
        onMouseLeave={hide}
        onFocus={show}
        onBlur={hide}
      >
        @{name}
      </Link>
      <span className={place ? "mention-card is-shown" : "mention-card"} role="tooltip" id={cardId} style={place ?? undefined}>
        <span className="mention-card-name">
          {assistant.name} <span className="quiet">{assistant.id}</span>
        </span>
        {assistant.description && <span className="mention-card-text">{assistant.description}</span>}
        <span className="quiet">{facts.join(" · ")}</span>
      </span>
    </span>
  );
}

/** Where the card goes on the screen: under the tag, or over it when the screen ends first. */
function placeCardBy(tag: HTMLElement): CSSProperties {
  const box = tag.getBoundingClientRect();
  const line = parseFloat(getComputedStyle(tag).lineHeight) || 22;
  const left = Math.max(0, Math.min(box.left, window.innerWidth - CARD_ACROSS));
  return box.bottom + CARD_LINES * line > window.innerHeight
    ? { left, bottom: window.innerHeight - box.top }
    : { left, top: box.bottom };
}
