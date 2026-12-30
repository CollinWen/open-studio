/**
 * useAssistantDirectory: every assistant, loaded once per page visit and
 * shared by everything that writes or shows a mention (the comment field's
 * "@" offer, the tags in a thread, a run's notes), so a thread of many
 * comments asks the backend once. Empty until loaded, and for visitors
 * (only the owner reads assistants). The studio's own list of assistants
 * (useStudioLists) asks through here too (askForAssistants): it shares only
 * a request still on its way, never a list that arrived earlier, so the
 * studio never asks for every assistant twice and never shows an old list.
 * Signing out forgets it (forgetAssistantDirectory).
 *
 * Used by CommentForm, EntryComments, CommentList and RunDetail. Who is running now is
 * runsNow.ts, which keeps itself fresh.
 */

import { useEffect, useState } from "react";
import { fetchAssistants } from "../../api/assistantsApi";
import type { Assistant } from "../../types/assistant";

let request: Promise<Assistant[]> | null = null;
let onItsWay = false;

/**
 * Every assistant. `reuse` says which request already made will do: "any" (the directory: a list that
 * arrived earlier is fine) or "on its way" (the studio: only one not yet answered; otherwise a new one).
 */
export function askForAssistants(reuse: "any" | "on its way"): Promise<Assistant[]> {
  if (request && (reuse === "any" || onItsWay)) return request;
  const asked = fetchAssistants();
  request = asked;
  onItsWay = true;
  asked
    .catch(() => {
      if (request === asked) request = null;
    })
    .finally(() => {
      if (request === asked) onItsWay = false;
    });
  return asked;
}

/** Forgets the list (signing out), so the next sign-in asks again. */
export function forgetAssistantDirectory(): void {
  request = null;
  onItsWay = false;
}

export function useAssistantDirectory(): Assistant[] {
  const [assistants, setAssistants] = useState<Assistant[]>([]);
  useEffect(() => {
    let current = true;
    askForAssistants("any")
      .catch(() => [])
      .then((found) => current && setAssistants(found));
    return () => {
      current = false;
    };
  }, []);
  return assistants;
}
