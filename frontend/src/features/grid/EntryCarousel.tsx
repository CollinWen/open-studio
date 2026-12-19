/**
 * EntryCarousel: the "carousel" view, a gallery that shows one entry at a
 * time, after Cover Flow and the Photos viewer. The entry in focus stands
 * in the middle of the screen, whole and large; the ones before and after
 * it stand small beside it, in a row on the same baseline, like the rest
 * of a show seen from the middle of the room. Under it, its label set the
 * way a board's title field is: "kind · date" and its title, large, on the
 * left half, "why it's here" on the right half; then "previous", "next"
 * and where you are ("3 / 33").
 *
 * Each entry stands in its own shape: the one in focus at the stage's
 * height, the others small. The row slides along a track (it isn't
 * scrolled), so the one in focus can grow and the others shrink as you go
 * (useCarouselTrack places and animates it). A swipe, a sideways trackpad
 * stroke (useCarouselSwipe), the arrow keys (once the stage has focus) and
 * "previous" / "next" move one entry; clicking a small one brings it to the
 * middle; clicking the one in focus opens its page. The one in focus is in
 * the address (?at=<id>, useBrowseParams), so Back returns to it. Pictures
 * are drawn up to a few past the one in focus, never further ahead. An entry that doesn't match the
 * picked tag or months is faded, as in the grid.
 *
 * Used by BoardPage. Looks: .entry-carousel in styles/board.css.
 */

import { useEffect, useRef, useState, type MouseEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import type { Entry } from "../../types/entry";
import { formatDate } from "../entries/formatDate";
import { EntryCover } from "./EntryCover";
import { isFaded, type Highlight } from "./entryHighlight";
import { EntryMarks, isWriteup } from "./EntryMarks";
import { useCarouselSwipe } from "./useCarouselSwipe";
import { useCarouselTrack } from "./useCarouselTrack";

interface Props {
  entries: Entry[];
  highlight: Highlight;
  /** The entry in focus (?at=), and where to keep it as it changes. */
  at: string | null;
  onFocus: (id: string) => void;
}

// How far past the one in focus pictures are drawn (all the ones before it stay drawn).
const DRAWN_AHEAD = 8;

export function EntryCarousel({ entries, highlight, at, onFocus }: Props) {
  const navigate = useNavigate();
  const [focus, setFocus] = useState(() => Math.max(entries.findIndex((entry) => entry.id === at), 0));
  const index = Math.min(focus, entries.length - 1);
  const current = entries[index];
  const stage = useRef<HTMLDivElement>(null);
  const track = useRef<HTMLDivElement>(null);
  const { prepare } = useCarouselTrack(stage, track, index);
  const go = (next: number) => {
    const bounded = Math.max(0, Math.min(entries.length - 1, next));
    if (bounded === index) return;
    prepare();
    setFocus(bounded);
  };
  const swipe = useCarouselSwipe((direction) => go(index + direction));

  // The address follows once you stop, not on every step of a quick run through.
  useEffect(() => {
    if (!current || current.id === at) return;
    const settle = window.setTimeout(() => onFocus(current.id), 250);
    return () => window.clearTimeout(settle);
  }, [current?.id]);

  const pick = (place: number) => (event: MouseEvent) => {
    if (swipe.wasDragged() || place !== index) event.preventDefault();
    if (!swipe.wasDragged() && place !== index) go(place);
  };

  if (!current) return null;
  const textOnly = (entry: Entry) => isWriteup(entry) || entry.media.length === 0;
  return (
    <div className="entry-carousel">
      <div
        ref={stage}
        className="carousel-stage"
        tabIndex={0}
        aria-label="entries, one at a time"
        {...swipe.handlers}
        onKeyDown={(event) => {
          if (event.key === "ArrowRight") go(index + 1);
          else if (event.key === "ArrowLeft") go(index - 1);
          else if (event.key === "Enter") navigate(`/entry/${current.id}`);
          else return;
          event.preventDefault();
        }}
      >
        <div ref={track} className="carousel-track">
          {entries.map((entry, place) => (
            <Link
              key={entry.id}
              to={`/entry/${entry.id}`}
              tabIndex={-1}
              draggable={false}
              aria-current={place === index ? "true" : undefined}
              className={[
                "carousel-slide",
                place === index && "is-focus",
                textOnly(entry) && "is-text",
                isFaded(entry, highlight) && "is-faded",
              ]
                .filter(Boolean)
                .join(" ")}
              onClick={pick(place)}
            >
              {place <= index + DRAWN_AHEAD &&
                (textOnly(entry) ? (
                  <span className="carousel-words">{place === index ? entry.description || entry.title : entry.title}</span>
                ) : (
                  <EntryCover media={entry.media} title={entry.title} full={place === index} />
                ))}
            </Link>
          ))}
        </div>
      </div>
      <div className="carousel-label" aria-live="polite">
        <div className="carousel-label-name">
          <p className="carousel-line quiet">
            <EntryMarks entry={current} />
            {current.kind} · {formatDate(current.occurred_at)}
            {!isWriteup(current) && current.media.length > 1 && ` · ${current.media.length} pictures`}
          </p>
          <Link to={`/entry/${current.id}`} className="carousel-title">
            {current.title}
          </Link>
        </div>
        {/* A card of words already shows its "why" on the stage. */}
        <p className="carousel-why">{!textOnly(current) && current.description}</p>
      </div>
      <p className="carousel-steps">
        <span className="word-list">
          <button type="button" disabled={index === 0} onClick={() => go(index - 1)}>
            previous
          </button>
          <button type="button" disabled={index >= entries.length - 1} onClick={() => go(index + 1)}>
            next
          </button>
        </span>
        <span className="quiet">
          {index + 1} / {entries.length}
        </span>
      </p>
    </div>
  );
}
