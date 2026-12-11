/**
 * EntryNotes: an entry's "why it's here" on its entry page, as it was typed
 * (PlainText). A short note (one paragraph, a few sentences) is set in the
 * large size, light, like a lead paragraph you take in at a glance; a longer
 * one is running text at the body size and a readable measure. So the size
 * of the words follows how much there is to read. Used by EntryPage.
 */

import { PlainText } from "../../components/PlainText";

/** The longest note, in characters, still set large as a lead. */
const LEAD_NOTE_MAX_LENGTH = 240;

export function EntryNotes({ text }: { text: string }) {
  if (!text) return null;
  const isLead = text.length <= LEAD_NOTE_MAX_LENGTH && !text.includes("\n");
  return <PlainText text={text} className={isLead ? "prose is-lead" : "prose"} />;
}
