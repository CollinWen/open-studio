/**
 * countRuns: how many runs a list holds, as the studio writes it: "100+"
 * when the backend listed as many as it lists at most (RUNS_LISTED), since
 * older ones are left out.
 *
 * Used by StudioPage (the runs section's count) and AssistantActivity.
 */

import { RUNS_LISTED } from "../../api/runsApi";

export function countRuns(runs: unknown[]): number | string {
  return runs.length >= RUNS_LISTED ? `${RUNS_LISTED}+` : runs.length;
}
