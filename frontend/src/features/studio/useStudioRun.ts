/**
 * useStudioRun: the run a run's page ( /studio/runs/<id> ) shows: from the
 * studio's list when it's among the newest, otherwise asked for by its id,
 * so an older run's page opens too. Undefined while it's being looked for,
 * null once it's known not to be there.
 *
 * Used by StudioPage.
 */

import { useEffect, useState } from "react";
import { fetchRun } from "../../api/runsApi";
import type { Run } from "../../types/run";

export function useStudioRun(id: string | undefined, studioRuns: Run[] | null): Run | null | undefined {
  const listed = id ? studioRuns?.find((run) => run.id === id) : undefined;
  const [fetched, setFetched] = useState<{ id: string; run: Run | null } | null>(null);
  const needed = Boolean(id && studioRuns && !listed);

  useEffect(() => {
    if (!needed || !id) return;
    let current = true;
    fetchRun(id)
      .then((run) => current && setFetched({ id, run }))
      .catch(() => current && setFetched({ id, run: null }));
    return () => {
      current = false;
    };
  }, [id, needed]);

  if (!id) return null;
  if (listed) return listed;
  if (!studioRuns) return undefined;
  return fetched?.id === id ? fetched.run : undefined;
}
