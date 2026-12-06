/**
 * Calls to the backend's assistant endpoints (backend/app/features/assistants/routes.py):
 * every assistant and what it's doing (anyone), and, for the owner, adding,
 * changing (description, manifest, boards, skills, add-ons and the
 * instructions for each), its triggers (what starts a run for it on its own),
 * pausing and removing assistants, one assistant's AGENTS.md
 * as its runs get it, and every assistant as assistants.yaml. Assistants have no token of
 * their own: tokens are runs (runsApi.ts).
 */

import type { Assistant, Trigger, TriggerSettings } from "../types/assistant";
import { backendRequest } from "./backendRequest";

export const fetchAssistants = () => backendRequest<Assistant[]>("/api/assistants");

export interface AssistantSettings {
  description: string;
  manifest: string;
  boards: string[];
  skills: string[];
  addons: string[];
  addon_instructions: Record<string, string>;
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

export const updateAssistant = (name: string, changes: Partial<AssistantSettings & LeadSettings> & { active?: boolean }) =>
  backendRequest<Assistant>(assistantPath(name), { method: "PATCH", body: JSON.stringify(changes) });

export const removeAssistant = (name: string) => backendRequest<void>(assistantPath(name), { method: "DELETE" });

/** The AGENTS.md its runs get, from its settings as saved: what it has and how to use each. */
export const fetchAgentsMd = (name: string) => backendRequest<string>(`${assistantPath(name)}/agents-md`, { asText: true });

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
