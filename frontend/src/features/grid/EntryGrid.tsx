/**
 * EntryGrid: the picture views. Entries are dealt into columns in turn
 * (first to the first column, second to the second, and so on), each column
 * a stack of unframed cards with pictures keeping their own shapes (a masonry
 * layout). Dealing in turn, rather than letting the browser balance the
 * columns, means more entries only ever add to the bottom: what's on screen
 * stays put as the board draws further (useShownCount). The size (small,
 * medium, large) and the screen set how many columns (--grid-columns, read
 * by useGridColumns; see .entry-grid in styles/board.css).
 *
 * A card with a place in arriveOrder rises in when its page
 * arrives; one without (a board's first page) comes in with the whole view.
 * The cards of the first rows (FIRST_SCREEN_ROWS, about the first screen)
 * ask for their pictures first and at once; the rest wait their turn as
 * they near the screen, so on a slow connection what's in view isn't
 * sharing the line with pictures further down.
 */

import { useRef, type ReactNode } from "react";
import type { Entry } from "../../types/entry";
import { EntryCard } from "./EntryCard";
import { isFaded, type Highlight } from "./entryHighlight";
import { useGridColumns } from "./useGridColumns";

// How many rows of cards, from the top, count as the first screen: their pictures are asked for first.
const FIRST_SCREEN_ROWS = 2;

interface Props {
  entries: Entry[];
  highlight: Highlight;
  size: "small" | "medium" | "large";
  arriveOrder?: (entry: Entry) => number | undefined;
}

export function EntryGrid({ entries, highlight, size, arriveOrder }: Props) {
  const grid = useRef<HTMLDivElement>(null);
  const columnCount = useGridColumns(grid, size);
  const cards: ReactNode[] = entries.map((entry, index) => (
    <EntryCard
      key={entry.id}
      entry={entry}
      faded={isFaded(entry, highlight)}
      arriveOrder={arriveOrder?.(entry)}
      firstScreen={index < columnCount * FIRST_SCREEN_ROWS}
    />
  ));
  const columns: ReactNode[][] = Array.from({ length: columnCount }, () => []);
  cards.forEach((card, index) => columns[index % columnCount].push(card));

  return (
    <div ref={grid} className={`entry-grid entry-grid-${size}`}>
      {columns.map((column, index) => (
        <div key={index} className="entry-grid-column">
          {column}
        </div>
      ))}
    </div>
  );
}
