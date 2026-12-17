/**
 * useRunEntries: the entries a run added (its record lists their ids), as
 * the run's page names them. Taken from the studio's entries when those are
 * already loaded; otherwise each is asked for by its id, so a run's page
 * never waits on every entry in the studio to name a few. Until one
 * arrives it's marked `reading` (the page shows a quiet "reading"); one
 * that can't be read (removed since), or has no title, is named by its id.
 *
 * Used by RunDetail.
 */

import { useEffect, useState } from "react";
import { fetchEntry } from "../../api/entriesApi";
import type { Entry } from "../../types/entry";

export interface AddedEntry {
  id: string;
  /** Its title, or its id when it has none or can't be read. */
  title: string;
  kind: string;
  /** True until it has been read. */
  reading?: boolean;
}

export function useRunEntries(ids: string[], studioEntries: Entry[] | null): AddedEntry[] {
  const [fetched, setFetched] = useState<Record<string, AddedEntry>>({});
  const key = ids.join(",");

  useEffect(() => {
    if (studioEntries) return;
    let current = true;
    for (const id of ids) {
      if (fetched[id]) continue;
      fetchEntry(id)
        .then((entry) => current && setFetched((known) => ({ ...known, [id]: named(entry) })))
        .catch(() => current && setFetched((known) => ({ ...known, [id]: { id, title: id, kind: "" } })));
    }
    return () => {
      current = false;
    };
    // Ask again only when the run's entries change, or the studio's arrive instead.
  }, [key, studioEntries === null]);

  return ids.map((id) => {
    const listed = studioEntries?.find((entry) => entry.id === id);
    if (listed) return named(listed);
    if (fetched[id]) return fetched[id];
    // Once the studio's entries are in, one missing from them has gone; before that, it's being read.
    return studioEntries ? { id, title: id, kind: "" } : { id, title: "", kind: "", reading: true };
  });
}

/** An entry as a row names it: by its title, or by its id when it has no title. */
function named(entry: Entry): AddedEntry {
  return { id: entry.id, title: entry.title.trim() || entry.id, kind: entry.kind };
}
