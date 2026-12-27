/**
 * Calls to the backend's assistant endpoints (backend/app/features/assistants/routes.py):
 * every assistant and what it's doing (anyone; without manifests), one
 * assistant's manifest, and, for the owner, adding,
 * changing (description, manifest, boards, skills, add-ons and the
 * instructions for each), having the studio choose its skills again, its triggers (what starts a run for it on its own),
 * pausing and removing assistants, removing a lesson one saved, and every assistant as assistants.yaml. Assistants have no token of
 * their own: tokens are runs (runsApi.ts).
 */

import type { Assistant, Trigger, TriggerSettings } from "../types/assistant";
import { backendRequest } from "./backendRequest";

/** Every assistant, without manifests (they're long; an assistant's page reads its own with fetchManifest). */
export const fetchAssistants = () => backendRequest<Assistant[]>("/api/assistants?manifests=false");

/** One assistant's manifest: its standing job, in the owner's words. */
export const fetchManifest = (name: string) =>
  backendRequest<{ manifest: string }>(assistantPath(name)).then((assistant) => assistant.manifest);

export interface AssistantSettings {
  description: string;
  manifest: string;
  boards: string[];
  skills: string[];
  addons: string[];
  addon_instructions: Record<string, string>;
}

/** Skills the owner took off the studio's choice (only on an assistant that's already there). */
export interface SkillsLeftOut {
  skills_left_out: string[];
}

/** The owner's lead settings: whether it leads (and which boards, doing what), and which lead leads it. */
export interface LeadSettings {
  lead: boolean;
  lead_boards: string[];
  lead_can: string[];
  led_by: string;
}

const assistantPath = (name: string) => `/api/assistants/${encodeURIComponent(name)}`;

export const addAssistant = (assistant: { name: string } & AssistantSettings) =>
  backendRequest<Assistant>("/api/assistants", { method: "POST", body: JSON.stringify(assistant) });

export const updateAssistant = (
  name: string,
  changes: Partial<AssistantSettings & LeadSettings & SkillsLeftOut> & { active?: boolean },
) => backendRequest<Assistant>(assistantPath(name), { method: "PATCH", body: JSON.stringify(changes) });

/** Have the studio choose its skills from the catalog again, now. */
export const chooseSkillsAgain = (name: string) =>
  backendRequest<Assistant>(`${assistantPath(name)}/choose-skills`, { method: "POST" });

export const removeAssistant = (name: string) => backendRequest<void>(assistantPath(name), { method: "DELETE" });

/** Remove a lesson it saved for itself: its next run starts without it. */
export const removeLesson = (name: string, id: string) =>
  backendRequest<void>(`${assistantPath(name)}/lessons/${id}`, { method: "DELETE" });

/** Every assistant as assistants.yaml (no tokens), as text, for the owner to download. */
export const fetchAssistantsYaml = () => backendRequest<string>("/api/assistants/export", { asText: true });

const triggersPath = (name: string) => `${assistantPath(name)}/triggers`;

export const fetchTriggers = (name: string) => backendRequest<Trigger[]>(triggersPath(name));

export const addTrigger = (name: string, trigger: TriggerSettings) =>
  backendRequest<Trigger>(triggersPath(name), { method: "POST", body: JSON.stringify(trigger) });

export const updateTrigger = (name: string, id: string, changes: Partial<TriggerSettings>) =>
  backendRequest<Trigger>(`${triggersPath(name)}/${id}`, { method: "PATCH", body: JSON.stringify(changes) });

export const removeTrigger = (name: string, id: string) =>
  backendRequest<void>(`${triggersPath(name)}/${id}`, { method: "DELETE" });
