/**
 * EntryMarks: the few small words, in the accent, that say what an entry is
 * at a glance, before its kind and date: "new" (added in the last week),
 * "write-up" (its first media item is one) and, for what visitors can't
 * see in the list, its visibility ("unlisted", "private"). Nothing when none
 * applies. The only color on a card besides the work's.
 *
 * Used by EntryCard (the grid) and EntryRows (rows). Looks: .entry-mark in
 * styles/board.css.
 */

import type { Entry } from "../../types/entry";

// How long an entry counts as new after it was added to the studio.
const NEW_FOR_DAYS = 7;
const DAY_MS = 24 * 60 * 60 * 1000;

export function EntryMarks({ entry }: { entry: Entry }) {
  const marks = [
    Date.now() - Date.parse(entry.created_at) < NEW_FOR_DAYS * DAY_MS && "new",
    isWriteup(entry) && "write-up",
    entry.visibility !== "public" && entry.visibility,
  ].filter(Boolean);
  if (marks.length === 0) return null;
  return <span className="entry-mark">{marks.join(" · ")} · </span>;
}

export function isWriteup(entry: Entry): boolean {
  return entry.media[0]?.type === "html";
}
