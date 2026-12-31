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
 * The lists the open section shows (`first`, from StudioPage) are asked for
 * first, and the rest once those are in, so on a slow connection the section
 * doesn't share its download with lists it doesn't show; the other counts
 * in the section line fill in just after. `refresh` asks again for one list
 * alone (answering a question changes only the waiting count).
 *
 * The runs are the exception: they're kept, and asked for again every few
 * seconds, by entries/runsNow.ts, so what's running is always current.
 *
 * Used by StudioPage.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { fetchAddons } from "../../api/addonsApi";
import { fetchBoards } from "../../api/boardsApi";
import { fetchWaitingCount } from "../../api/commentsApi";
import { fetchEntries } from "../../api/entriesApi";
import { fetchTags } from "../../api/tagsApi";
import { askForAssistants, forgetAssistantDirectory } from "../entries/useAssistantDirectory";
import type { Addon } from "../../types/addon";
import type { Assistant } from "../../types/assistant";
import type { Board, Entry, Tag } from "../../types/entry";
import type { Run } from "../../types/run";
import { askForRuns, forgetRuns, useRunsNow } from "../entries/runsNow";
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

export type StudioList = keyof StudioLists;

// How each list is asked for.
const FETCHES: { [K in StudioList]: () => Promise<StudioLists[K]> } = {
  entries: fetchEntries,
  boards: fetchBoards,
  tags: fetchTags,
  addons: fetchAddons,
  // The assistant directory's request when it's still on its way (asked at the same moment); otherwise a new one.
  assistants: () => askForAssistants("on its way"),
  runs: askForRuns,
  waiting: fetchWaitingCount,
};
const ALL_LISTS = Object.keys(FETCHES) as StudioList[];

/** Asks for one list and keeps it, unless the owner signed out while it was on its way. */
function askFor(key: StudioList, setLists: (update: (current: StudioLists) => StudioLists) => void) {
  const askedDuring = signIns;
  return FETCHES[key]()
    .then((list) => {
      if (askedDuring !== signIns) return;
      kept = { ...kept, [key]: list };
      setLists((current) => ({ ...current, [key]: list }));
    })
    .catch(console.error);
}

/** `first`: the lists the open section shows, asked for before the others. */
export function useStudioLists(signedIn: boolean, first: StudioList[]) {
  const [lists, setLists] = useState<StudioLists>(kept);
  // The latest section's needs, so `reload` stays the same function as the section changes.
  const needed = useRef(first);
  needed.current = first;

  const reload = useCallback(() => {
    const firstLists = needed.current;
    const others = ALL_LISTS.filter((key) => !firstLists.includes(key));
    Promise.all(firstLists.map((key) => askFor(key, setLists))).then(() =>
      others.forEach((key) => askFor(key, setLists)),
    );
  }, []);

  // Asks again for one list only, when nothing else could have changed (answering a question: the waiting count).
  const refresh = useCallback((key: StudioList) => {
    askFor(key, setLists);
  }, []);

  useEffect(() => {
    if (signedIn) {
      reload();
    } else {
      signIns += 1;
      forgetRuns();
      forgetAssistantDirectory();
      kept = NOTHING_YET;
      setLists(NOTHING_YET);
    }
  }, [signedIn, reload]);
  useOnEntrySaved(reload);

  // The runs keep themselves fresh, so what's running shows without reloading the page.
  return { ...lists, runs: useRunsNow({ on: signedIn }), reload, refresh };
}
