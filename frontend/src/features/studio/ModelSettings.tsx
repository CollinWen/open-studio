/**
 * ModelSettings: the settings page's "Models" section, one row per job that
 * uses a model on OpenRouter (tags, skills, pictures, embeddings, runs,
 * texting, voice): its name, a field to pick its model from OpenRouter's list (common
 * ones first), and what the job does. A pick is saved when you choose one,
 * press enter or click away; emptying the field puts the job back on its
 * default. When OpenRouter's list can't be read, the section says so once.
 *
 * One assistant's own model is picked on its page (AssistantModel).
 * Used by StudioSettings. The jobs and their lists come from the backend
 * (features/model_settings/).
 */

import { useEffect, useState } from "react";
import { fetchModelJobs, pickModel } from "../../api/modelSettingsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { PageSection } from "../../components/PageSection";
import type { ModelJob } from "../../types/modelSetting";
import { ModelField } from "./ModelField";

export function ModelSettings() {
  const [jobs, setJobs] = useState<ModelJob[] | null>(null);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    fetchModelJobs()
      .then(setJobs)
      .catch((error) => setProblem(error instanceof Error ? error.message : String(error)));
  }, []);

  return (
    <PageSection caption="Models">
      <p className="setting-note">
        {problem ||
          (jobs ? "The model on OpenRouter each job uses. Leave a field empty for its default." : <LoadingWord />)}
        {jobs?.some((job) => !job.live) && " OpenRouter's list couldn't be read, so only common models are offered."}
      </p>
      {jobs?.map((job) => <ModelJobField key={job.job} job={job} />)}
    </PageSection>
  );
}

const SAVING = "saving…";

function ModelJobField({ job: first }: { job: ModelJob }) {
  const [job, setJob] = useState(first);
  const [model, setModel] = useState(first.picked ? first.model : "");
  const [status, setStatus] = useState("");
  const listId = `models-${job.job}`;

  async function save(next: string) {
    if (next.trim() === (job.picked ? job.model : "")) return;
    setStatus(SAVING);
    try {
      const saved = await pickModel(job.job, next);
      setJob(saved);
      setModel(saved.picked ? saved.model : "");
      setStatus("saved");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : String(error));
    }
  }

  const fallback = job.default_model || "the sandbox's own";
  return (
    <div className="setting-row">
      <label className="setting-name" htmlFor={`${listId}-field`}>
        {job.job}
      </label>
      <div className="setting-field">
        <ModelField
          id={`${listId}-field`}
          label={`${job.job} model`}
          value={model}
          placeholder={fallback}
          choices={job.choices}
          onType={setModel}
          onPick={save}
        />
      </div>
      <p className="setting-about">
        {job.explains}
        {status && " "}
        {status === SAVING ? <LoadingWord>{status}</LoadingWord> : status}
      </p>
    </div>
  );
}
