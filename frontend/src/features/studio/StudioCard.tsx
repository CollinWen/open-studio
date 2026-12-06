/**
 * StudioCard: one thing in a studio list's grid view (?view=grid), as a
 * framed card of words, its title set large first and its lines under it,
 * roomy enough to read (near a square, growing with what it says). Opens
 * its page (`to`) or, for an add-on, its window (`onOpen`). Faded when the
 * thing is paused, ran out or is hidden.
 *
 * The one card for every studio section but entries (which use the board's
 * own EntryCard): AssistantCard, RunCard, and the boards, tags, add-ons and
 * comments grids. Looks: .studio-card in styles/studio.css, on the entry
 * cards' frame (board.css).
 */

import type { ReactNode } from "react";
import { Link } from "react-router-dom";

interface Props {
  title: ReactNode;
  to?: string;
  onOpen?: () => void;
  faded?: boolean;
  /** Its lines under the title; a last line of running text can be set as the card's "why". */
  children?: ReactNode;
}

export function StudioCard({ title, to, onOpen, faded = false, children }: Props) {
  const className = ["entry-card", "studio-card", faded && "is-faded"].filter(Boolean).join(" ");
  const inside = (
    <>
      <span className="entry-card-title">{title}</span>
      {children}
    </>
  );
  if (to)
    return (
      <Link to={to} className={className}>
        {inside}
      </Link>
    );
  return (
    <button type="button" className={className} onClick={onOpen}>
      {inside}
    </button>
  );
}

/** The studio's cards, three across (two on a tablet, one on a phone). */
export function StudioCards({ children }: { children: ReactNode }) {
  return <div className="entry-grid studio-cards">{children}</div>;
}
