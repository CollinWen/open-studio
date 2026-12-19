/**
 * ModelSettings: the settings page's "Models" section, one row per job that
 * uses a model on OpenRouter (tags, skills, pictures, embeddings, runs,
 * texting, voice): its name, a field to pick its model from OpenRouter's list (common
 * ones first), and what the job does. A pick is saved when you choose one,
 * press enter or click away; emptying the field puts the job back on its
 * default. When OpenRouter's list can't be read, the section says so once.
 *
 * Used by StudioSettings. The jobs and their lists come from the backend
 * (features/model_settings/).
 */

import { useEffect, useState } from "react";
import { fetchModelJobs, pickModel } from "../../api/modelSettingsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { PageSection } from "../../components/PageSection";
import type { ModelJob } from "../../types/modelSetting";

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
        <input
          id={`${listId}-field`}
          list={listId}
          value={model}
          placeholder={fallback}
          aria-label={`${job.job} model`}
          onChange={(event) => {
            setModel(event.target.value);
            // A pick from the list arrives without a typing kind; save it then. Typed ids wait for
            // enter or a click away, so "openai/gpt-4o" isn't saved on the way to "openai/gpt-4o-mini".
            const typing = (event.nativeEvent as InputEvent).inputType;
            const picked = !typing || typing === "insertReplacementText";
            if (picked && job.choices.some((choice) => choice.id === event.target.value)) save(event.target.value);
          }}
          onBlur={() => save(model)}
          onKeyDown={(event) => event.key === "Enter" && save(model)}
        />
        <datalist id={listId}>
          {job.choices.map((choice) => (
            <option key={choice.id} value={choice.id}>
              {choice.common ? `${choice.name} · common` : choice.name}
            </option>
          ))}
        </datalist>
      </div>
      <p className="setting-about">
        {job.explains}
        {status && " "}
        {status === SAVING ? <LoadingWord>{status}</LoadingWord> : status}
      </p>
    </div>
  );
}
