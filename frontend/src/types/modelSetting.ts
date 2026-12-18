/**
 * Model settings data shapes, matching backend/app/features/model_settings/schemas.py:
 * one of the studio's jobs that uses a model on OpenRouter (tags, pictures,
 * embeddings, runs, texting, voice), the model it uses now and the ones it could use.
 */

export interface ModelChoice {
  id: string;
  name: string;
  /** One of the few shown first. */
  common: boolean;
}

export interface ModelJob {
  job: string;
  explains: string;
  model: string;
  /** What it uses without a pick ("" for runs: the sandbox's own). */
  default_model: string;
  picked: boolean;
  choices: ModelChoice[];
  /** Whether OpenRouter's live list was reached; if not, choices are only the common ones. */
  live: boolean;
}
