/**
 * runsNow: the newest runs, shared by everything on the page that shows who
 * is running, and asked for again every POLL_EVERY while any of it is on
 * screen (and the tab is looked at), so a run that starts, changes its status
 * or ends shows without reloading. One request serves them all.
 *
 * `askForRuns` asks now (the studio's lists do, after a change);
 * `forgetRuns` drops them on signing out, with any reply still on its way.
 *
 * Used by useStudioLists (the studio's runs) and by
 * EntryComments, CommentList and RunDetail (the names in a thread).
 */

import { useEffect, useSyncExternalStore } from "react";
import { fetchRuns } from "../../api/runsApi";
import type { Run } from "../../types/run";

const POLL_EVERY = 15_000;

let latest: Run[] | null = null;
// The newest request's number: an older one that answers late, or after signing out, is dropped.
let asked = 0;
let timer: number | undefined;
const watching = new Set<() => void>();

function keep(runs: Run[] | null) {
  latest = runs;
  watching.forEach((tell) => tell());
}

export function askForRuns(): Promise<Run[]> {
  const mine = ++asked;
  return fetchRuns().then((runs) => {
    if (mine === asked) keep(runs);
    return runs;
  });
}

export function forgetRuns() {
  asked += 1;
  keep(null);
}

function poll() {
  if (!document.hidden) askForRuns().catch(() => undefined); // The next one may work.
}

function watch(tell: () => void) {
  watching.add(tell);
  if (watching.size === 1) {
    timer = window.setInterval(poll, POLL_EVERY);
    document.addEventListener("visibilitychange", poll);
  }
  return () => {
    watching.delete(tell);
    if (watching.size === 0) {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", poll);
    }
  };
}

const watchNothing = () => () => undefined;

/** The newest runs, kept fresh while this is shown; null until they first arrive. `on` false (signed
 * out) asks for nothing; `askFirst` asks at once when none are kept, for a page that doesn't itself. */
export function useRunsNow({ on, askFirst = false }: { on: boolean; askFirst?: boolean }): Run[] | null {
  const runs = useSyncExternalStore(on ? watch : watchNothing, () => latest);
  useEffect(() => {
    if (on && askFirst && !latest) poll();
  }, [on, askFirst]);
  return on ? runs : null;
}
