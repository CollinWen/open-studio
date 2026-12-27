/**
 * Skill data shapes, matching backend/app/features/skills/schemas.py: one
 * skill the studio can give an assistant, read from the assistant resources
 * (ASSISTANT_RESOURCES on the backend).
 */

export interface Skill {
  name: string;
  /** What it's for and when to use it, from its SKILL.md. */
  description: string;
  /** Where it was read from, as written in ASSISTANT_RESOURCES. */
  source: string;
}

/** Every run gets these before its assistant's own (backend skills/service.py BASE_SKILLS). */
export const CORE_SKILLS = [
  "open-studio",
  "studio-collaborator",
  "reporting-run-status",
  "navigating-boards",
  "standard-technical-english",
  "self-learning",
];

/** A skill the studio chose for an assistant from its setup (backend assistants/skill_choice.py). */
export interface ChosenSkill {
  name: string;
  /** One short sentence on why it suits the assistant, from the model that chose it. */
  reason: string;
}
