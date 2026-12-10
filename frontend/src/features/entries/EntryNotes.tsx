/**
 * EntryNotes: an entry's "why it's here" on its entry page, as running text
 * at a readable measure, as it was typed (PlainText). Used by EntryPage.
 */

import { PlainText } from "../../components/PlainText";

export function EntryNotes({ text }: { text: string }) {
  if (!text) return null;
  return <PlainText text={text} className="prose" />;
}
