/**
 * EntryPage ( /entry/:id ): one entry on its own. First its title field,
 * the same height as every page's (the hang line): the title set very large,
 * and along its foot every fact about the entry in a row of small captions
 * across the columns (the wall label: board, kind, date, source, tags).
 * Under the hang line, the reading across the page: the notes (a short one
 * set large, as a lead), then every picture and write-up. Related entries
 * follow underneath.
 * The large studio mark holds the page until the entry itself arrives.
 * The owner also sees "edit" at the top of the wall label (it opens the
 * entry form over this page, ?edit=<id>, and the page reloads after a save),
 * and the entry's comments (EntryComments, at #comments: private, so only the
 * owner sees them here): a third column beside the reading on a wide
 * screen, under it on a narrower one. A quiet row at the foot says what the
 * studio read (EntryReading).
 */

import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { fetchEntry, fetchRelatedEntries } from "../api/entriesApi";
import { isOwnerSignedIn } from "../api/ownerSignIn";
import { LabelRow } from "../components/LabelRow";
import { LoadingMark } from "../components/LoadingMark";
import { SiteFooter } from "../components/SiteFooter";
import { EntryComments } from "../features/entries/EntryComments";
import { EntryReading } from "../features/entries/EntryReading";
import { EntryNotes } from "../features/entries/EntryNotes";
import { MediaSeries } from "../features/entries/MediaSeries";
import { RelatedEntries } from "../features/entries/RelatedEntries";
import { WallLabel } from "../features/entries/WallLabel";
import { useOnEntrySaved } from "../features/studio/entrySavedEvent";
import type { Entry } from "../types/entry";

export function EntryPage() {
  const { id = "" } = useParams();
  const [entry, setEntry] = useState<Entry | null>(null);
  // null while on its way.
  const [related, setRelated] = useState<Entry[] | null>(null);
  const [missing, setMissing] = useState(false);

  const load = useCallback(() => {
    setMissing(false);
    fetchEntry(id)
      .then(setEntry)
      .catch(() => setMissing(true));
    fetchRelatedEntries(id)
      .then(setRelated)
      .catch(() => setRelated([]));
  }, [id]);

  useEffect(() => {
    setEntry(null);
    setRelated(null);
    load();
  }, [load]);
  useOnEntrySaved(load);

  return (
    <>
      <main>
        {!missing && !entry && <LoadingMark />}
        {missing && (
          <header className="title-field">
            <h1 className="display title-field-title">Nothing here</h1>
            <p className="title-field-foot quiet">This entry was removed, or isn't shown to visitors.</p>
          </header>
        )}
        {entry && (
          <>
            <header className="title-field">
              <h1 className="display title-field-title">{entry.title}</h1>
              <div className="title-field-foot entry-facts">
                <WallLabel
                  entry={entry}
                  ownerActions={
                    isOwnerSignedIn() && (
                      <p className="word-list entry-owner-actions">
                        <Link to={`?edit=${entry.id}`} replace>edit</Link>
                        <span className="quiet">{entry.visibility}</span>
                      </p>
                    )
                  }
                />
              </div>
            </header>
            <LabelRow>
              <div className={isOwnerSignedIn() ? "entry-layout has-comments" : "entry-layout"}>
                <div className="entry-main">
                  <EntryNotes text={entry.description} />
                  <MediaSeries media={entry.media} title={entry.title} />
                </div>
                {isOwnerSignedIn() && <EntryComments entryId={entry.id} />}
              </div>
            </LabelRow>
            <RelatedEntries entries={related ?? []} />
            {isOwnerSignedIn() && (
              // A new key after each save (updated_at), so it checks again whether a reading is under way.
              <EntryReading key={entry.updated_at} entryId={entry.id} onReadingDone={load} />
            )}
          </>
        )}
      </main>
      <SiteFooter />
    </>
  );
}
