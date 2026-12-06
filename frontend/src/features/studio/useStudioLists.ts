/**
 * useStudioLists: everything the studio page shows, loaded once the owner
 * is signed in and again after any change (`reload`, and whenever an
 * entry is saved): the entries, boards, tags, add-ons, assistants and runs, and
 * the questions waiting on the owner (for the comments section's count).
 * Each is null until it has arrived, so a section's count only shows once
 * it's known.
 *
 * Used by StudioPage.
 */

import { useCallback, useEffect, useState } from "react";
import { fetchAddons } from "../../api/addonsApi";
import { fetchAssistants } from "../../api/assistantsApi";
import { fetchBoards } from "../../api/boardsApi";
import { fetchComments } from "../../api/commentsApi";
import { fetchEntries } from "../../api/entriesApi";
import { fetchRuns } from "../../api/runsApi";
import { fetchTags } from "../../api/tagsApi";
import type { Addon } from "../../types/addon";
import type { Assistant } from "../../types/assistant";
import type { Comment } from "../../types/comment";
import type { Board, Entry, Tag } from "../../types/entry";
import type { Run } from "../../types/run";
import { useOnEntrySaved } from "./entrySavedEvent";

export function useStudioLists(signedIn: boolean) {
  const [entries, setEntries] = useState<Entry[] | null>(null);
  const [boards, setBoards] = useState<Board[] | null>(null);
  const [tags, setTags] = useState<Tag[] | null>(null);
  const [addons, setAddons] = useState<Addon[] | null>(null);
  const [assistants, setAssistants] = useState<Assistant[] | null>(null);
  const [runs, setRuns] = useState<Run[] | null>(null);
  const [openQuestions, setOpenQuestions] = useState<Comment[] | null>(null);

  const reload = useCallback(() => {
    fetchEntries().then(setEntries).catch(console.error);
    fetchBoards().then(setBoards).catch(console.error);
    fetchTags().then(setTags).catch(console.error);
    fetchAddons().then(setAddons).catch(console.error);
    fetchAssistants().then(setAssistants).catch(console.error);
    fetchRuns().then(setRuns).catch(console.error);
    fetchComments({ open: true }).then(setOpenQuestions).catch(console.error);
  }, []);

  useEffect(() => {
    if (signedIn) reload();
  }, [signedIn, reload]);
  useOnEntrySaved(reload);

  return { entries, boards, tags, addons, assistants, runs, openQuestions, reload };
}
