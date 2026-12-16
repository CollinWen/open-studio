/**
 * useRunEntries: the entries a run added (its record lists their ids), as
 * the run's page names them. Taken from the studio's entries when those are
 * already loaded; otherwise each is asked for by its id, so a run's page
 * never waits on every entry in the studio to name a few. Until one
 * arrives its title is empty (the page shows a quiet "reading"); one that
 * can't be read (removed since) is named by its id.
 *
 * Used by RunDetail.
 */

import { useEffect, useState } from "react";
import { fetchEntry } from "../../api/entriesApi";
import type { Entry } from "../../types/entry";

export interface AddedEntry {
  id: string;
  title: string;
  kind: string;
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
        .then((entry) => current && setFetched((known) => ({ ...known, [id]: entry })))
        .catch(() => current && setFetched((known) => ({ ...known, [id]: { id, title: id, kind: "" } })));
    }
    return () => {
      current = false;
    };
    // Ask again only when the run's entries change, or the studio's arrive instead.
  }, [key, studioEntries === null]);

  return ids.map((id) => {
    const known = studioEntries?.find((entry) => entry.id === id) ?? fetched[id];
    if (known) return known;
    // Not read yet; once the studio's entries are in, one missing from them has gone.
    return { id, title: studioEntries ? id : "", kind: "" };
  });
}
