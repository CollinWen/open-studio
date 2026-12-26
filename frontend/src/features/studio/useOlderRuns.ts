/**
 * useOlderRuns: the runs older than the newest ones the studio holds, a page
 * (RUNS_LISTED) at a time, so the runs list can reach every run, not only the
 * newest. `more` asks for the next page; `hasMore` stays true while each page
 * came back full. Starts over when the list changes to another assistant.
 *
 * Used by RunList, under its list ("more").
 */

import { useState } from "react";
import { fetchRuns, RUNS_LISTED } from "../../api/runsApi";
import type { Run } from "../../types/run";

interface OlderRuns {
  /** The newest runs, then every older page asked for, without repeats. */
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
      .then((page) => setOlder({ assistant, runs: [...own.runs, ...page], full: page.length === RUNS_LISTED }))
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  return { runs, hasMore, loading, more };
}
