/**
 * useAssistantDirectory: every assistant, loaded once per page visit and
 * shared by everything that writes or shows a mention (the comment field's
 * "@" offer, the tags in a thread, a run's notes), so a thread of many
 * comments asks the backend once. Empty until loaded, and for visitors
 * (only the owner reads assistants). The studio's own list of assistants
 * (useStudioLists) asks through here too (askForAssistants), so whichever
 * asks second gets the request already on its way: the studio never asks for
 * every assistant twice.
 *
 * Used by CommentForm, EntryComments, CommentList and RunDetail. Who is running now is
 * runsNow.ts, which keeps itself fresh.
 */

import { useEffect, useState } from "react";
import { fetchAssistants } from "../../api/assistantsApi";
import type { Assistant } from "../../types/assistant";

let request: Promise<Assistant[]> | null = null;

/** Every assistant: the request already made, or a new one when there's none or `fresh` asks for one. */
export function askForAssistants(fresh = false): Promise<Assistant[]> {
  if (fresh || !request) {
    const asked = fetchAssistants();
    request = asked;
    asked.catch(() => {
      if (request === asked) request = null;
    });
  }
  return request;
}

export function useAssistantDirectory(): Assistant[] {
  const [assistants, setAssistants] = useState<Assistant[]>([]);
  useEffect(() => {
    let current = true;
    askForAssistants()
      .catch(() => [])
      .then((found) => current && setAssistants(found));
    return () => {
      current = false;
    };
  }, []);
  return assistants;
}
