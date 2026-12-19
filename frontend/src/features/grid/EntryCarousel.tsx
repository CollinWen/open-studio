/**
 * EntryCarousel: the "carousel" view, a gallery that shows one entry at a
 * time, after Cover Flow, the Photos viewer and Apple TV's rows: the entry
 * in focus sits in the middle of the screen, whole, at the stage's height
 * in its own shape, while the ones before and after it wait at the edges,
 * smaller and faded, so you can see the sequence go on. Under it, centred
 * as a gallery's label is: "kind · date", its title set large, the first
 * lines of "why it's here", then "previous", where you are ("3 / 33") and
 * "next". An entry with no picture shows its words set large instead.
 *
 * A swipe or a trackpad moves one entry at a time and always comes to rest
 * with one in the middle; so do the arrow keys (once the stage has focus)
 * and "previous" / "next". Clicking a waiting entry brings it to the
 * middle; clicking the one in focus opens its page. The one in focus is in
 * the address (?at=<id>, useBrowseParams), so Back returns to it and a link
 * can point at it. markerRef sits at the strip's far end, so more entries
 * are drawn as the visitor nears it (useShownCount). An entry that doesn't
 * match the picked tag or months is faded, as in the grid.
 *
 * Used by BoardPage. Looks: .entry-carousel in styles/board.css.
 */

import { useEffect, useLayoutEffect, useRef, useState, type MouseEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import type { Entry } from "../../types/entry";
import { formatDate } from "../entries/formatDate";
import { EntryCover } from "./EntryCover";
import { isFaded, type Highlight } from "./entryHighlight";
import { EntryMarks, isWriteup } from "./EntryMarks";

interface Props {
  entries: Entry[];
  highlight: Highlight;
  /** The entry in focus (?at=), and where to keep it as it changes. */
  at: string | null;
  onFocus: (id: string) => void;
  markerRef?: (element: HTMLElement | null) => void;
}

export function EntryCarousel({ entries, highlight, at, onFocus, markerRef }: Props) {
  const strip = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();
  const asked = entries.findIndex((entry) => entry.id === at);
  const [focus, setFocus] = useState(Math.max(asked, 0));
  const current = entries[Math.min(focus, entries.length - 1)];

  // Before the first paint, so the stage opens on its entry (the one in the address, or the first) already centred.
  useLayoutEffect(() => {
    centre(strip.current, Math.max(asked, 0), "instant");
  }, []);

  // The slide nearest the middle is in focus, read as the strip moves.
  const readFocus = () => {
    const element = strip.current;
    if (!element) return;
    const middle = element.scrollLeft + element.clientWidth / 2;
    let nearest = 0;
    let best = Infinity;
    element.querySelectorAll<HTMLElement>(".carousel-slide").forEach((slide, index) => {
      const distance = Math.abs(slide.offsetLeft + slide.offsetWidth / 2 - middle);
      if (distance < best) [nearest, best] = [index, distance];
    });
    setFocus(nearest);
  };

  // The address follows once the strip comes to rest, not on every frame of a swipe.
  useEffect(() => {
    if (!current || current.id === at) return;
    const settle = window.setTimeout(() => onFocus(current.id), 250);
    return () => window.clearTimeout(settle);
  }, [current?.id]);

  const go = (index: number) => {
    if (index < 0 || index >= entries.length) return;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    centre(strip.current, index, still ? "instant" : "smooth");
  };
  const pick = (index: number) => (event: MouseEvent) => {
    if (index === focus) return;
    event.preventDefault();
    go(index);
  };

  if (!current) return null;
  const currentIsText = isWriteup(current) || current.media.length === 0;
  return (
    <div className="entry-carousel">
      <div
        ref={strip}
        className="carousel-strip"
        tabIndex={0}
        aria-label="entries, one at a time"
        onScroll={readFocus}
        onKeyDown={(event) => {
          if (event.key === "ArrowRight") go(focus + 1);
          else if (event.key === "ArrowLeft") go(focus - 1);
          else if (event.key === "Enter") navigate(`/entry/${current.id}`);
          else return;
          event.preventDefault();
        }}
      >
        {entries.map((entry, index) => (
          <Link
            key={entry.id}
            to={`/entry/${entry.id}`}
            tabIndex={-1}
            aria-current={index === focus ? "true" : undefined}
            className={[
              "carousel-slide",
              index === focus && "is-focus",
              (isWriteup(entry) || entry.media.length === 0) && "is-text",
              isFaded(entry, highlight) && "is-faded",
            ]
              .filter(Boolean)
              .join(" ")}
            onClick={pick(index)}
          >
            {isWriteup(entry) || entry.media.length === 0 ? (
              <span className="carousel-words">{entry.description || entry.title}</span>
            ) : (
              <EntryCover media={entry.media} title={entry.title} full />
            )}
          </Link>
        ))}
        <span ref={markerRef} className="carousel-end" aria-hidden="true" />
      </div>
      <div className="carousel-caption" aria-live="polite">
        <p className="carousel-line quiet">
          <EntryMarks entry={current} />
          {current.kind} · {formatDate(current.occurred_at)}
          {!isWriteup(current) && current.media.length > 1 && ` · ${current.media.length} pictures`}
        </p>
        <Link to={`/entry/${current.id}`} className="carousel-title">
          {current.title}
        </Link>
        {/* A card of words already shows its "why" on the stage. */}
        {current.description && !currentIsText && <p className="carousel-why">{current.description}</p>}
        <p className="word-list carousel-steps">
          <button type="button" disabled={focus === 0} onClick={() => go(focus - 1)}>
            previous
          </button>
          <span className="quiet">
            {focus + 1} / {entries.length}
          </span>
          <button type="button" disabled={focus >= entries.length - 1} onClick={() => go(focus + 1)}>
            next
          </button>
        </p>
      </div>
    </div>
  );
}

/** Scroll the strip so its slide number `index` sits in the middle. */
function centre(element: HTMLDivElement | null, index: number, behavior: ScrollBehavior) {
  const slide = element?.querySelectorAll<HTMLElement>(".carousel-slide")[index];
  if (!element || !slide) return;
  element.scrollTo({ left: slide.offsetLeft - (element.clientWidth - slide.offsetWidth) / 2, behavior });
}
