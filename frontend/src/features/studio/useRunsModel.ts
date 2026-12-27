/**
 * useRunsModel: the studio's model for runs and the ones to pick from (the
 * settings page's "runs" job), for a field that picks another for one
 * assistant or one run. Null until read; a failed read leaves it null, and an
 * id can still be typed.
 *
 * Used by AssistantModel and TokenForm.
 */

import { useEffect, useState } from "react";
import { fetchModelJobs } from "../../api/modelSettingsApi";
import type { ModelJob } from "../../types/modelSetting";

export function useRunsModel(): ModelJob | null {
  const [job, setJob] = useState<ModelJob | null>(null);
  useEffect(() => {
    fetchModelJobs()
      .then((jobs) => setJob(jobs.find((one) => one.job === "runs") ?? null))
      .catch(() => setJob(null));
  }, []);
  return job;
}

/** What a field shows when empty: the model that's used then. */
export const describeDefaultModel = (job: ModelJob | null) =>
  job?.model ? `the studio's: ${job.model}` : "the studio's model for runs";
