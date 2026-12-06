/**
 * useMentionCompletion: completing a name after "@" in a text field. While
 * the word before the caret is "@" plus the start of one of the given names,
 * it offers the names that fit (at most MAX_SHOWN); arrow keys move through
 * them, Enter or Tab picks one, Escape puts them away, and picking writes
 * "@name " in place of what was typed. Knows nothing of assistants: any list of
 * names works.
 *
 * Used by TextEditor (its `mentions`), which shows the offer with MentionList.
 */

import { useState, type KeyboardEvent, type RefObject } from "react";

const MAX_SHOWN = 6;
// "@" and the start of a name, right before the caret, not inside a word or an email address.
const TYPED_MENTION = /(?:^|[^\w.@])@([a-z0-9-]*)$/i;

export function useMentionCompletion(fieldRef: RefObject<HTMLTextAreaElement | null>, value: string, names: string[], onChange: (text: string) => void) {
  const [caret, setCaret] = useState<number | null>(null);
  const [highlighted, setHighlighted] = useState(0);
  const [dismissedAt, setDismissedAt] = useState<number | null>(null);

  const typed = caret === null || !names.length ? null : TYPED_MENTION.exec(value.slice(0, caret));
  const prefix = typed ? typed[1].toLowerCase() : "";
  const matches =
    typed && dismissedAt !== caret ? names.filter((name) => name.toLowerCase().startsWith(prefix)).slice(0, MAX_SHOWN) : [];
  const shown = matches.length > 0 && !(matches.length === 1 && matches[0].toLowerCase() === prefix);
  const active = Math.min(highlighted, Math.max(matches.length - 1, 0));

  /** Call whenever the caret may have moved (typing, clicking, arrow keys). */
  const noteCaret = () => setCaret(fieldRef.current?.selectionStart ?? null);

  const pick = (name: string) => {
    if (caret === null) return;
    const start = caret - prefix.length - 1;
    const next = `${value.slice(0, start)}@${name} ${value.slice(caret)}`;
    onChange(next);
    const at = start + name.length + 2;
    setCaret(at);
    setHighlighted(0);
    requestAnimationFrame(() => {
      fieldRef.current?.focus();
      fieldRef.current?.setSelectionRange(at, at);
    });
  };

  /** Handles the keys that work the offer; true when it used the key. */
  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>): boolean => {
    if (!shown) return false;
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      const step = event.key === "ArrowDown" ? 1 : -1;
      setHighlighted((active + step + matches.length) % matches.length);
    } else if (event.key === "Enter" || event.key === "Tab") {
      pick(matches[active]);
    } else if (event.key === "Escape") {
      setDismissedAt(caret);
    } else {
      return false;
    }
    event.preventDefault();
    return true;
  };

  return { matches: shown ? matches : [], active, pick, noteCaret, onKeyDown };
}
