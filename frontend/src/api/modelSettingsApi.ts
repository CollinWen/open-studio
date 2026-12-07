/**
 * Calls to the backend's model settings (owner only): which model each of
 * the studio's jobs uses and could use, and picking one ("" for its default).
 */

import type { ModelJob } from "../types/modelSetting";
import { backendRequest } from "./backendRequest";

export const fetchModelJobs = () => backendRequest<ModelJob[]>("/api/model-settings");

export const pickModel = (job: string, model: string) =>
  backendRequest<ModelJob>(`/api/model-settings/${encodeURIComponent(job)}`, {
    method: "PUT",
    body: JSON.stringify({ model }),
  });
