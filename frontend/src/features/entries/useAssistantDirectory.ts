/**
 * useAssistantDirectory: every assistant, loaded once per page visit and
 * shared by everything that writes or shows a mention (the comment field's
 * "@" offer, the tags in a thread, a run's notes), so a thread of many
 * comments asks the backend once. Empty until loaded, and for visitors
 * (only the owner reads assistants).
 *
 * Used by CommentForm, EntryComments, CommentList and RunDetail. Who is running now is
 * runsNow.ts, which keeps itself fresh.
 */

import { useEffect, useState } from "react";
import { fetchAssistants } from "../../api/assistantsApi";
import type { Assistant } from "../../types/assistant";

let loading: Promise<Assistant[]> | null = null;

export function useAssistantDirectory(): Assistant[] {
  const [assistants, setAssistants] = useState<Assistant[]>([]);
  useEffect(() => {
    loading ??= fetchAssistants().catch(() => {
      loading = null;
      return [];
    });
    let current = true;
    loading.then((found) => current && setAssistants(found));
    return () => {
      current = false;
    };
  }, []);
  return assistants;
}
