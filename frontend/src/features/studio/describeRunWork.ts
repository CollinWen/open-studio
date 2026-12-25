/**
 * describeRunWork: what a run did, counted, one line for each kind of thing:
 * "3 entries", "2 comments", "1 plan"; "nothing yet" (or "nothing", once
 * it's over) when it did none.
 *
 * Used by RunList and RunCard.
 */

import type { Run } from "../../types/run";
import { isLive } from "../entries/runPhase";

export function describeRunWork(run: Run): string[] {
  const counted: [number, string, string][] = [
    [run.added.length, "entry", "entries"],
    [run.comments, "comment", "comments"],
    [run.plans, "plan", "plans"],
  ];
  const lines = counted.filter(([count]) => count > 0).map(([count, one, many]) => `${count} ${count === 1 ? one : many}`);
  return lines.length ? lines : [isLive(run) ? "nothing yet" : "nothing"];
}
