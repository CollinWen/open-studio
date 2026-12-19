/**
 * EntryCarousel: the "carousel" view. A board's entries side by side on one
 * strip that scrolls sideways, a few at a time, so the eye meets one picture
 * after another instead of a wall of cards and words. Every picture keeps
 * its own shape at one height (a filmstrip); a card with no picture is
 * three page columns wide. Each card is the board's EntryCard, cut to its
 * title and "kind · date" (its "why it's here" is on the entry's page).
 *
 * "previous" and "next" under the strip move it by a screen; a trackpad,
 * a finger or the arrow keys (once the strip has focus) move it too, and it
 * always comes to rest with a card on the left edge. markerRef sits at the
 * strip's far end, so more entries are drawn as the visitor nears it
 * (useShownCount). Faded cards don't match the picked tag or months, as in
 * the grid. Used by BoardPage. Looks: .entry-carousel in styles/board.css.
 */

import { useEffect, useRef, useState } from "react";
import type { Entry } from "../../types/entry";
import { EntryCard } from "./EntryCard";
import { isFaded, type Highlight } from "./entryHighlight";

interface Props {
  entries: Entry[];
  highlight: Highlight;
  arriveOrder?: (entry: Entry) => number | undefined;
  markerRef?: (element: HTMLElement | null) => void;
}

export function EntryCarousel({ entries, highlight, arriveOrder, markerRef }: Props) {
  const strip = useRef<HTMLDivElement>(null);
  const [ends, setEnds] = useState({ atStart: true, atEnd: false });

  const readEnds = () => {
    const element = strip.current;
    if (!element) return;
    const { scrollLeft, scrollWidth, clientWidth } = element;
    // A pixel of slack: scroll positions can land on fractions.
    setEnds({ atStart: scrollLeft <= 1, atEnd: scrollLeft + clientWidth >= scrollWidth - 1 });
  };
  // Again when more cards are drawn or the window changes width.
  useEffect(() => {
    readEnds();
    window.addEventListener("resize", readEnds);
    return () => window.removeEventListener("resize", readEnds);
  }, [entries.length]);

  const step = (direction: 1 | -1) => {
    const element = strip.current;
    if (!element) return;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    element.scrollBy({ left: direction * element.clientWidth, behavior: still ? "auto" : "smooth" });
  };

  return (
    <div className="entry-carousel">
      <div ref={strip} className="entry-carousel-strip" tabIndex={0} aria-label="entries, side by side" onScroll={readEnds}>
        {entries.map((entry) => (
          <EntryCard key={entry.id} entry={entry} faded={isFaded(entry, highlight)} arriveOrder={arriveOrder?.(entry)} />
        ))}
        <span ref={markerRef} className="entry-carousel-end" aria-hidden="true" />
      </div>
      <div className="word-list entry-carousel-steps">
        <button type="button" disabled={ends.atStart} onClick={() => step(-1)}>
          previous
        </button>
        <button type="button" disabled={ends.atEnd} onClick={() => step(1)}>
          next
        </button>
      </div>
    </div>
  );
}
