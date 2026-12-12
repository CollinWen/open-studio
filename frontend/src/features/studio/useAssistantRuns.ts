/**
 * useAssistantRuns: one assistant's runs, newest first. The studio's list
 * holds only the newest runs of every assistant together, so an assistant
 * whose runs are older would seem to have none: this shows the ones in that
 * list at once, then asks the backend for the assistant's own newest runs,
 * and asks again whenever the studio's list is reloaded.
 *
 * Used by AssistantDetail (its activity) and StudioPage (runs ?assistant=).
 */

import { useEffect, useState } from "react";
import { fetchRuns } from "../../api/runsApi";
import type { Run } from "../../types/run";

export function useAssistantRuns(name: string, studioRuns: Run[] | null, assistantId?: string): Run[] | null {
  const [fetched, setFetched] = useState<{ name: string; runs: Run[] } | null>(null);

  useEffect(() => {
    if (!name) return;
    let current = true;
    fetchRuns(name)
      .then((runs) => current && setFetched({ name, runs }))
      .catch(console.error);
    return () => {
      current = false;
    };
  }, [name, studioRuns]);

  const runs = fetched?.name === name ? fetched.runs : studioRuns?.filter((run) => run.assistant === name) ?? null;
  // Runs keep their assistant's name; a later assistant given the same name inherits none of them.
  return assistantId && runs ? runs.filter((run) => run.assistant_id === assistantId) : runs;
}
