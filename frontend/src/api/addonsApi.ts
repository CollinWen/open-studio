/**
 * Calls to the backend's add-on endpoints (backend/app/features/addons/routes.py),
 * all for the owner: every add-on, defining one (its guide starts from a
 * template), changing its guide, removing one, an add-on's actions to pick
 * from, connecting one to its account on Composio's own sign-in page, the
 * record of calls runs made through the studio, and approving or declining
 * one waiting on the owner. Which assistants use an add-on, and what each may
 * do with it, is saved with the assistant (assistantsApi.ts).
 */

import type { Addon, AddonCall, AddonCallState, AddonKind, CatalogTool } from "../types/addon";
import { backendRequest } from "./backendRequest";

const addonPath = (name: string) => `/api/addons/${encodeURIComponent(name)}`;

export const fetchAddons = () => backendRequest<Addon[]>("/api/addons");

export const addAddon = (addon: { name: string; kind: AddonKind; service: string }) =>
  backendRequest<Addon>("/api/addons", { method: "POST", body: JSON.stringify(addon) });

export const updateAddonGuide = (name: string, guide: string) =>
  backendRequest<Addon>(addonPath(name), { method: "PATCH", body: JSON.stringify({ guide }) });

export const removeAddon = (name: string) => backendRequest<void>(addonPath(name), { method: "DELETE" });

export const fetchAddonCatalog = (name: string, words = "") =>
  backendRequest<CatalogTool[]>(`${addonPath(name)}/catalog${words ? `?q=${encodeURIComponent(words)}` : ""}`);

/** The address of Composio's sign-in page for this add-on, which sends the owner back to returnUrl. */
export const startAddonConnection = (name: string, returnUrl: string) =>
  backendRequest<{ url: string }>(`${addonPath(name)}/connect`, {
    method: "POST",
    body: JSON.stringify({ return_url: returnUrl }),
  });

/** Keep the account Composio sent the owner back with; the backend checks it first. */
export const saveAddonConnection = (name: string, connectedAccountId: string) =>
  backendRequest<Addon>(`${addonPath(name)}/connection`, {
    method: "POST",
    body: JSON.stringify({ connected_account_id: connectedAccountId }),
  });

/** The record of add-on calls, newest first: one run's, one add-on's, or those in one state. */
export function fetchAddonCalls(filters: { run?: string; addon?: string; state?: AddonCallState }) {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(filters)) if (value) params.set(name, value);
  return backendRequest<AddonCall[]>(`/api/addon-calls?${params}`);
}

/** Approve a waiting call (the studio runs it now, as its run) or decline it. */
export const answerAddonCall = (id: string, approve: boolean) =>
  backendRequest<AddonCall>(`/api/addon-calls/${encodeURIComponent(id)}/answer`, {
    method: "POST",
    body: JSON.stringify({ approve }),
  });
