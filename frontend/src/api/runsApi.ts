/**
 * Calls to the backend's run endpoints (backend/app/features/runs/routes.py),
 * for the owner: every run, newest first; one run; the plans runs wrote; and
 * issuing a token, which starts a run and returns its kit once. Agents
 * finish their own runs.
 */

import type { Run, RunCreate, RunKit, RunNote } from "../types/run";
import { backendRequest } from "./backendRequest";

export const fetchRuns = () => backendRequest<Run[]>("/api/runs");

export const fetchRun = (id: string) => backendRequest<Run>(`/api/runs/${id}`);

/** Plans, newest first: one run's (`run`) or one agent's (`agent`). */
export function fetchRunNotes(filters: { run?: string; agent?: string }) {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(filters)) if (value) params.set(name, value);
  return backendRequest<RunNote[]>(`/api/runs/notes?${params}`);
}

export const issueToken = (run: RunCreate) =>
  backendRequest<RunKit>("/api/runs", { method: "POST", body: JSON.stringify(run) });
