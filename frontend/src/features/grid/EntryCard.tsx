/**
 * EntryCard: one entry in the home grid. Its cover picture (if any), then a
 * small wall label: title, "kind · date" (plus how many pictures, if several),
 * led by its marks in the accent when it's new, a write-up or not public
 * (EntryMarks), and the first lines of "why it's here". An entry with no picture (a write-up, a note) has its title set
 * large in the picture's place, so its card isn't a thin strip of words.
 * The whole card links to the entry's page.
 *
 * Faded (not hidden) when a tag filter is on and this entry doesn't match,
 * so crossovers between topics stay visible. With an arriveOrder it rises
 * into place when its page of entries arrives, after the ones before it.
 */

import type { CSSProperties } from "react";
import { Link } from "react-router-dom";
import type { Entry } from "../../types/entry";
import { formatDate } from "../entries/formatDate";
import { EntryCover } from "./EntryCover";
import { EntryMarks, isWriteup } from "./EntryMarks";

interface Props {
  entry: Entry;
  faded: boolean;
  arriveOrder?: number;
  /** On the board's first screen: its picture is asked for first (EntryGrid). */
  firstScreen?: boolean;
}

export function EntryCard({ entry, faded, arriveOrder, firstScreen = false }: Props) {
  const arriving = arriveOrder !== undefined;
  const writeup = isWriteup(entry);
  const pictureless = writeup || entry.media.length === 0;
  return (
    <Link
      to={`/entry/${entry.id}`}
      className={["entry-card", pictureless && "is-text", faded && "is-faded", arriving && "is-arriving"]
        .filter(Boolean)
        .join(" ")}
      style={arriving ? ({ "--arrive-order": arriveOrder } as CSSProperties) : undefined}
    >
      <EntryCover media={entry.media} title={entry.title} firstScreen={firstScreen} />
      <span className="entry-card-title">{entry.title}</span>
      <span className="quiet entry-card-meta">
        <EntryMarks entry={entry} />
        {entry.kind} · {formatDate(entry.occurred_at)}
        {!writeup && entry.media.length > 1 && ` · ${entry.media.length} pictures`}
      </span>
      {entry.description && <span className="entry-card-why">{entry.description}</span>}
    </Link>
  );
}
