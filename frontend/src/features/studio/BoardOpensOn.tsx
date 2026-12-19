/**
 * BoardOpensOn: how a board opens for anyone whose address picks nothing,
 * set by the owner: its view (the board's own marks: three sizes of
 * pictures, the carousel, rows) on one line, its order (recent, oldest,
 * title) on the next. Each pick saves at once. A visitor can still pick
 * another view or order on the board; this is only where it starts.
 *
 * Used by BoardSetup, on a board's page in the studio.
 */

import type { ReactNode } from "react";
import { Icon } from "../../components/Icon";
import { Dot, MarkChoice } from "../../components/MarkChoice";
import { WordChoice } from "../../components/WordChoice";
import type { Board } from "../../types/entry";
import { DEFAULT_VIEW, SORTS, VIEWS } from "../grid/useBrowseParams";

interface Props {
  board: Board;
  onChange: (changes: { default_view?: string; default_sort?: string }) => void;
}

const MARKS: Record<(typeof VIEWS)[number], { mark: ReactNode; label: string }> = {
  small: { mark: <Dot size="small" />, label: "small pictures" },
  medium: { mark: <Dot size="medium" />, label: "medium pictures" },
  large: { mark: <Dot size="large" />, label: "large pictures" },
  carousel: { mark: <Icon name="carousel" />, label: "carousel" },
  rows: { mark: <Icon name="rows" />, label: "rows" },
};
// A search always sorts by relevance first, so it's no way to open a board.
const ORDERS = SORTS.filter((sort) => sort !== "relevance");

export function BoardOpensOn({ board, onChange }: Props) {
  const view = board.default_view || DEFAULT_VIEW;
  const sort = board.default_sort || "recent";
  return (
    <div className="board-opens-on">
      <span className="mark-list" role="group" aria-label="opens on">
        {VIEWS.map((option) => (
          <MarkChoice
            key={option}
            mark={MARKS[option].mark}
            label={`opens on ${MARKS[option].label}`}
            active={view === option}
            onPick={() => onChange({ default_view: option })}
          />
        ))}
      </span>
      <span className="word-list" role="group" aria-label="opens in order">
        {ORDERS.map((option) => (
          <WordChoice key={option} label={option} active={sort === option} onPick={() => onChange({ default_sort: option })} />
        ))}
      </span>
    </div>
  );
}
