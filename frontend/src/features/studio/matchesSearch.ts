/**
 * matchesSearch: whether a studio list's search (?q=) finds a thing: every
 * word typed appears somewhere in its texts, as typed, ignoring case
 * ("scout bread" finds the assistant scout on the bread board). Plain word
 * matching, not by meaning; an empty search finds everything.
 *
 * Used by every section of the studio page that filters its own list
 * (entries, boards, tags, add-ons, assistants, runs); comments are searched by
 * the backend.
 */

export function matchesSearch(query: string, ...texts: (string | null | undefined)[]): boolean {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (words.length === 0) return true;
  const haystack = texts.filter(Boolean).join(" ").toLowerCase();
  return words.every((word) => haystack.includes(word));
}
