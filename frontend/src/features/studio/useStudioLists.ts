/**
 * useStudioLists: everything the studio page shows, loaded once the owner
 * is signed in and again after any change (`reload`, and whenever an
 * entry is saved): the entries, boards, tags, add-ons, assistants and runs, and
 * how many questions wait on the owner (the comments section's count).
 * Each is null until it has first arrived, so a section's count only shows
 * once it's known.
 *
 * The lists are kept while the site is open (not in the browser's storage):
 * coming back to the studio from a board or an entry shows the last ones at
 * once, while they're asked for again and replaced as they arrive. Signing
 * out forgets them, and a list that arrives after signing out (asked for
 * before) is dropped, so the next sign-in never shows the old ones.
 *
 * Used by StudioPage.
 */

import { useCallback, useEffect, useState } from "react";
import { fetchAddons } from "../../api/addonsApi";
import { fetchAssistants } from "../../api/assistantsApi";
import { fetchBoards } from "../../api/boardsApi";
import { fetchWaitingCount } from "../../api/commentsApi";
import { fetchEntries } from "../../api/entriesApi";
import { fetchRuns } from "../../api/runsApi";
import { fetchTags } from "../../api/tagsApi";
import type { Addon } from "../../types/addon";
import type { Assistant } from "../../types/assistant";
import type { Board, Entry, Tag } from "../../types/entry";
import type { Run } from "../../types/run";
import { useOnEntrySaved } from "./entrySavedEvent";

interface StudioLists {
  entries: Entry[] | null;
  boards: Board[] | null;
  tags: Tag[] | null;
  addons: Addon[] | null;
  assistants: Assistant[] | null;
  runs: Run[] | null;
  waiting: number | null;
}

const NOTHING_YET: StudioLists = {
  entries: null,
  boards: null,
  tags: null,
  addons: null,
  assistants: null,
  runs: null,
  waiting: null,
};

// The last lists that arrived, kept between visits to the studio while the site stays open.
let kept: StudioLists = NOTHING_YET;
// Bumped on signing out: a reply to a request made before then is dropped, not kept.
let signIns = 0;

export function useStudioLists(signedIn: boolean) {
  const [lists, setLists] = useState<StudioLists>(kept);

  const reload = useCallback(() => {
    const askedDuring = signIns;
    const arrive =
      <K extends keyof StudioLists>(key: K) =>
      (list: StudioLists[K]) => {
        if (askedDuring !== signIns) return;
        kept = { ...kept, [key]: list };
        setLists((current) => ({ ...current, [key]: list }));
      };
    fetchEntries().then(arrive("entries")).catch(console.error);
    fetchBoards().then(arrive("boards")).catch(console.error);
    fetchTags().then(arrive("tags")).catch(console.error);
    fetchAddons().then(arrive("addons")).catch(console.error);
    fetchAssistants().then(arrive("assistants")).catch(console.error);
    fetchRuns().then(arrive("runs")).catch(console.error);
    fetchWaitingCount().then(arrive("waiting")).catch(console.error);
  }, []);

  useEffect(() => {
    if (signedIn) {
      reload();
    } else {
      signIns += 1;
      kept = NOTHING_YET;
      setLists(NOTHING_YET);
    }
  }, [signedIn, reload]);
  useOnEntrySaved(reload);

  return { ...lists, reload };
}
