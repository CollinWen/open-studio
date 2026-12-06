/**
 * formatRunName: what a run is called, so you can tell runs apart at a
 * glance: its assistant and when it started, "claudelog · Nov 24, 12:18 PM".
 * The run's own id is kept small beside it, for when it's needed.
 *
 * Used by the studio's runs (RunList, RunCard), a run's page (RunDetail)
 * and an assistant's page (AssistantDetail).
 */

import type { Run } from "../../types/run";
import { parseServerTime } from "../entries/formatTimeAgo";

/** A moment from the backend as a short date and time: "Nov 24, 12:18 PM". */
export function formatMoment(iso: string): string {
  return parseServerTime(iso).toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function formatRunName(run: Run): string {
  return `${run.assistant} · ${formatMoment(run.created_at)}`;
}
