/**
 * Calls to the backend's run endpoints (backend/app/features/runs/routes.py),
 * for the owner: the runs, newest first (RUNS_LISTED at a time, of every
 * assistant or of one); one run; the plans runs wrote; a run's log; and
 * issuing a token, which starts a run and returns its kit once; and deleting
 * one. Assistants finish their own runs.
 */

import type { Run, RunCreate, RunKit, RunLog, RunNote } from "../types/run";
import { backendRequest } from "./backendRequest";

// How many runs the backend lists at most (LIST_LIMIT in backend/app/features/runs/service.py).
export const RUNS_LISTED = 100;

/** The newest RUNS_LISTED runs: every assistant's, or one's (by its name); with `before` (the
 * oldest one's created_at), the next RUNS_LISTED older than that. */
export function fetchRuns(assistant?: string, before?: string) {
  const params = new URLSearchParams();
  if (assistant) params.set("assistant", assistant);
  if (before) params.set("before", before);
  const query = params.toString();
  return backendRequest<Run[]>(query ? `/api/runs?${query}` : "/api/runs");
}

export const fetchRun = (id: string) => backendRequest<Run>(`/api/runs/${id}`);

/** Plans, newest first: one run's (`run`) or one assistant's (`assistant`). */
export function fetchRunNotes(filters: { run?: string; assistant?: string }) {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(filters)) if (value) params.set(name, value);
  return backendRequest<RunNote[]>(`/api/runs/notes?${params}`);
}

/** What its sandbox printed, the newest part. */
export const fetchRunLog = (id: string) => backendRequest<RunLog>(`/api/runs/${id}/log`);

export const issueToken = (run: RunCreate) =>
  backendRequest<RunKit>("/api/runs", { method: "POST", body: JSON.stringify(run) });

/** Owner only: delete a run and its plans, finishing it first if it's live. What it added
 * (entries, comments) stays unless `withWhatItAdded`. */
export const deleteRun = (id: string, withWhatItAdded: boolean) =>
  backendRequest<void>(`/api/runs/${id}?with_what_it_added=${withWhatItAdded}`, { method: "DELETE" });
