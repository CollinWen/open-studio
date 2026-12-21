/**
 * useBrowseParams: everything about how a board is being browsed, kept in
 * the URL so any view is a link you can share or come back to:
 *
 *   ?tag=fermentation           highlight one tag
 *   ?from=2023-04&to=2024-09    highlight a span of months
 *   ?q=bread                    search
 *   ?view=rows                  small | medium | large | carousel | rows
 *   ?sort=oldest                recent | oldest | title | relevance
 *   ?at=<entry id>              the entry in focus in the carousel
 *
 * Which board is showing is the page's address itself ("/", "/b/bread").
 * Each board has its own default view and sort (set by the owner in the
 * studio's boards; a search always sorts by relevance first), given here
 * as boardDefaults. Default values are left out of the URL to keep links
 * clean, so a board's own link opens the way its owner set it.
 */

import { useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import type { MonthRange } from "./monthRange";

export const VIEWS = ["small", "medium", "large", "carousel", "rows"] as const;
export type View = (typeof VIEWS)[number];
export const DEFAULT_VIEW: View = "medium";

export const SORTS = ["recent", "oldest", "title", "relevance"] as const;
export type Sort = (typeof SORTS)[number];

export type Param = "tag" | "from" | "to" | "q" | "view" | "sort" | "at";
/** Everything that narrows what's highlighted or shown; "clear" removes all of these. */
export const FILTER_PARAMS: Param[] = ["tag", "from", "to", "q"];

const MONTH = /^\d{4}-\d{2}$/;

/** How a board opens when the address picks nothing (Board.default_view / default_sort). */
export interface BoardDefaults {
  view?: string;
  sort?: string;
}

export function useBrowseParams(boardDefaults: BoardDefaults = {}) {
  const [searchParams, setSearchParams] = useSearchParams();

  const tag = searchParams.get("tag");
  const from = searchParams.get("from") ?? "";
  const to = searchParams.get("to") ?? "";
  // The same object until the URL changes, so views keyed on it don't redo work on every render.
  const range = useMemo<MonthRange | null>(
    () => (MONTH.test(from) && MONTH.test(to) && from <= to ? { from, to } : null),
    [from, to],
  );
  const query = searchParams.get("q") ?? "";
  const defaultView = asOneOf(boardDefaults.view ?? null, VIEWS, DEFAULT_VIEW);
  const view = asOneOf(searchParams.get("view"), VIEWS, defaultView);
  const defaultSort: Sort = query ? "relevance" : asOneOf(boardDefaults.sort ?? null, SORTS, "recent");
  const sort = asOneOf(searchParams.get("sort"), SORTS, defaultSort);
  const at = searchParams.get("at");

  /** Set some values at once (null removes one). */
  const setParams = (values: Partial<Record<Param, string | null>>) => {
    setSearchParams(
      (current) => {
        const next = new URLSearchParams(current);
        for (const [name, value] of Object.entries(values)) {
          if (value) next.set(name, value);
          else next.delete(name);
        }
        return next;
      },
      { replace: continuesAnEdit(searchParams, values) },
    );
  };

  const setParam = (name: Param, value: string | null) => setParams({ [name]: value });
  const setRange = (picked: MonthRange | null) => setParams({ from: picked?.from ?? null, to: picked?.to ?? null });
  const clearFilters = () => setParams(Object.fromEntries(FILTER_PARAMS.map((name) => [name, null])));
  const hasFilters = Boolean(tag || range || query);

  return { tag, range, query, view, defaultView, at, sort, defaultSort, hasFilters, setParam, setRange, clearFilters };
}

/**
 * Typing a search or dragging the Time slider changes the URL many times a
 * second. The first change adds one Back step (so Back returns to where you
 * were before you began); the rest replace it. Starting, clearing and every
 * other pick add a step of their own. Moving through the carousel
 * (?at=) never adds a step: Back leaves the board, not the last entry.
 */
function continuesAnEdit(current: URLSearchParams, values: Partial<Record<Param, string | null>>): boolean {
  const keepsGoing = (name: Param) => name in values && Boolean(values[name]) && current.has(name);
  const onlyMoves = Object.keys(values).every((name) => name === "at");
  return onlyMoves || keepsGoing("q") || keepsGoing("from");
}

function asOneOf<T extends string>(value: string | null, options: readonly T[], fallback: T): T {
  return options.includes(value as T) ? (value as T) : fallback;
}
