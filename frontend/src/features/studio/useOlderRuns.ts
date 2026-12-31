/**
 * useOlderRuns: the runs older than the newest ones the studio holds, a page
 * (RUNS_LISTED) at a time, so the runs list can reach every run, not only the
 * newest. `more` asks for the next page; `hasMore` stays true while each page
 * came back full. Every run shown stays shown: the studio refreshes its newest
 * runs while you read, and a run pushed out of them by new ones is kept here
 * rather than lost between the two lists. Starts over when the list changes
 * to another assistant.
 *
 * Used by RunList, under its list ("more").
 */

import { useState } from "react";
import { fetchRuns, RUNS_LISTED } from "../../api/runsApi";
import type { Run } from "../../types/run";

interface OlderRuns {
  /** The newest runs, then every run shown before, without repeats. */
  runs: Run[];
  hasMore: boolean;
  loading: boolean;
  more: () => void;
}

export function useOlderRuns(newest: Run[], assistant?: string): OlderRuns {
  const [older, setOlder] = useState<{ assistant?: string; runs: Run[]; full: boolean }>({ runs: [], full: true });
  const [loading, setLoading] = useState(false);
  const own = older.assistant === assistant ? older : { runs: [], full: true };

  const known = new Set(newest.map((run) => run.id));
  const runs = [...newest, ...own.runs.filter((run) => !known.has(run.id))];
  const hasMore = newest.length >= RUNS_LISTED && own.full;

  const more = () => {
    const oldest = runs[runs.length - 1];
    if (!oldest || loading) return;
    setLoading(true);
    fetchRuns(assistant, oldest.created_at)
      // Everything on screen, not only the older pages: newest runs can't fall out between refreshes.
      .then((page) => setOlder({ assistant, runs: [...runs, ...page], full: page.length === RUNS_LISTED }))
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  return { runs, hasMore, loading, more };
}
