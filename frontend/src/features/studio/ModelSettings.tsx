/**
 * ModelSettings: the settings page's models, one fact per job that uses a
 * model on OpenRouter (tags, skills, pictures, embeddings, runs): a caption, what the
 * job does, and a field to pick its model from OpenRouter's list (common ones
 * first), saved when you pick one, press enter or click away. Emptying the
 * field puts the job back on its default.
 *
 * Used by StudioSettings. The jobs and their lists come from the backend
 * (features/model_settings/).
 */

import { useEffect, useState } from "react";
import { fetchModelJobs, pickModel } from "../../api/modelSettingsApi";
import { LoadingWord } from "../../components/LoadingWord";
import type { ModelJob } from "../../types/modelSetting";

export function ModelSettings() {
  const [jobs, setJobs] = useState<ModelJob[] | null>(null);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    fetchModelJobs()
      .then(setJobs)
      .catch((error) => setProblem(error instanceof Error ? error.message : String(error)));
  }, []);

  // Each fact is a <div> in the settings' <dl>, so waiting and problems are too.
  if (problem || !jobs)
    return (
      <div>
        <dt>Models</dt>
        <dd className="quiet">{problem || <LoadingWord />}</dd>
      </div>
    );
  return (
    <>
      {jobs.map((job) => (
        <ModelJobField key={job.job} job={job} />
      ))}
    </>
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
    <div>
      <dt>{job.job} model</dt>
      <dd className="model-setting">
        <input
          list={listId}
          value={model}
          placeholder={`default: ${fallback}`}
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
        <span className="quiet">
          {job.explains}
          {!job.live && " (Common models only: OpenRouter's list couldn't be read.)"}
          {status && " "}
          {status === SAVING ? <LoadingWord>{status}</LoadingWord> : status}
        </span>
      </dd>
    </div>
  );
}
