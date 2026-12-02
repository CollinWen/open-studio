/**
 * MentionList: the names offered while typing "@" in a TextEditor, as a
 * short list just under the field, the highlighted one on a shaded square.
 * Clicking one picks it. What's offered, and the keys, come from
 * useMentionCompletion.
 *
 * Used by TextEditor. Looks: .mention-list in styles/controls.css.
 */

interface Props {
  names: string[];
  active: number;
  onPick: (name: string) => void;
}

export function MentionList({ names, active, onPick }: Props) {
  if (names.length === 0) return null;
  return (
    <ul className="mention-list" role="listbox" aria-label="names to mention">
      {names.map((name, index) => (
        <li key={name} role="option" aria-selected={index === active}>
          <button
            type="button"
            className={index === active ? "square is-highlighted" : "square"}
            // Keep the caret in the field while the name is picked.
            onMouseDown={(event) => event.preventDefault()}
            onClick={() => onPick(name)}
          >
            @{name}
          </button>
        </li>
      ))}
    </ul>
  );
}
