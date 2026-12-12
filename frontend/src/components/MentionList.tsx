/**
 * MentionList: the names offered while typing "@" in a TextEditor, as a
 * short list just under the field, one a line: "@name" and, softer and cut
 * to the line, a note on who that is (for an assistant, what it's for), so
 * you can see whom you're addressing. The highlighted one is shaded.
 * Clicking one picks it. What's offered, and the keys, come from
 * useMentionCompletion.
 *
 * Used by TextEditor. Looks: .mention-list in styles/controls.css.
 */

/** One name that can follow an "@", with a few words on who it is. */
export interface MentionOption {
  name: string;
  note?: string;
}

interface Props {
  names: string[];
  /** Every option, for the notes of the names shown. */
  options: MentionOption[];
  active: number;
  onPick: (name: string) => void;
}

export function MentionList({ names, options, active, onPick }: Props) {
  if (names.length === 0) return null;
  return (
    <ul className="mention-list" role="listbox" aria-label="names to mention">
      {names.map((name, index) => (
        <li key={name} role="option" aria-selected={index === active}>
          <button
            type="button"
            className={index === active ? "mention-option is-highlighted" : "mention-option"}
            // Keep the caret in the field while the name is picked.
            onMouseDown={(event) => event.preventDefault()}
            onClick={() => onPick(name)}
          >
            <span className="mention-option-name">@{name}</span>
            <span className="mention-option-note">{options.find((option) => option.name === name)?.note}</span>
          </button>
        </li>
      ))}
    </ul>
  );
}
