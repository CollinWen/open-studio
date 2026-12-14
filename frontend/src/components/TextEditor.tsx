/**
 * TextEditor: the one field for writing more than a line, used everywhere
 * the site takes running text (an entry's notes, a board's brief, a tag's
 * description, an assistant's manifest). It grows with what you write instead of
 * scrolling inside itself (empty, it is as tall as its placeholder, so a
 * template shows whole). What you write is plain text: it is shown as
 * typed (PlainText), with web addresses made into links.
 *
 * ⌘/Ctrl Enter saves the form. A compact editor (inside a ledger row) is an
 * underline rather than a framed box. Given `mentions` (names, each with a
 * note on who it is), typing "@" offers the ones that fit under the field
 * (useMentionCompletion, MentionList). A `readOnly` editor keeps its place
 * and size but takes no typing (while its text is still loading).
 *
 * Looks: .text-editor in styles/controls.css. Shown text: PlainText.
 */

import { useLayoutEffect, useRef, type FocusEvent, type KeyboardEvent } from "react";
import { MentionList, type MentionOption } from "./MentionList";
import { useMentionCompletion } from "./useMentionCompletion";

interface Props {
  value: string;
  onChange: (text: string) => void;
  placeholder?: string;
  /** What screen readers call the field, when the placeholder is too long to (defaults to the placeholder). */
  label?: string;
  /** The fewest lines it shows when empty. */
  rows?: number;
  /** Called when focus leaves the whole editor (field and its mention list), not when you click a name in it. */
  onBlur?: () => void;
  autoFocus?: boolean;
  /** An underline instead of a framed box: for fields inside a list. */
  compact?: boolean;
  /** Names that can follow an "@": typing one offers those that fit, with their notes. */
  mentions?: MentionOption[];
  /** Shown at its size but not typed in, e.g. while what it edits is still loading. */
  readOnly?: boolean;
}

export function TextEditor({
  value,
  onChange,
  placeholder,
  label,
  rows = 3,
  onBlur,
  autoFocus,
  compact,
  mentions = [],
  readOnly,
}: Props) {
  const fieldRef = useRef<HTMLTextAreaElement>(null);
  const mention = useMentionCompletion(
    fieldRef,
    value,
    mentions.map((option) => option.name),
    onChange,
  );

  // Grow to fit the text, so the field never scrolls inside itself. Empty,
  // it fits its placeholder (a template to write over) instead: some
  // browsers leave a placeholder out of the field's height and cut it off.
  useLayoutEffect(() => {
    const field = fieldRef.current;
    if (!field) return;
    field.style.height = "auto";
    if (!value && placeholder) field.value = placeholder;
    field.style.height = `${field.scrollHeight}px`;
    if (!value && placeholder) field.value = "";
  }, [value, placeholder]);

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    const withModifier = event.metaKey || event.ctrlKey;
    if (!withModifier && mention.onKeyDown(event)) return;
    if (withModifier && event.key === "Enter") {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  }

  function leave(event: FocusEvent<HTMLDivElement>) {
    if (!event.currentTarget.contains(event.relatedTarget)) onBlur?.();
  }

  return (
    <div className={compact ? "text-editor is-compact" : "text-editor"} onBlur={leave}>
      <textarea
        ref={fieldRef}
        rows={rows}
        value={value}
        placeholder={placeholder}
        aria-label={label ?? placeholder}
        autoFocus={autoFocus}
        readOnly={readOnly}
        onChange={(event) => {
          onChange(event.target.value);
          mention.noteCaret();
        }}
        onSelect={mention.noteCaret}
        onKeyDown={onKeyDown}
      />
      <MentionList names={mention.matches} options={mentions} active={mention.active} onPick={mention.pick} />
    </div>
  );
}
