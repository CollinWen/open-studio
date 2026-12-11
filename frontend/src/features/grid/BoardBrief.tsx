/**
 * BoardBrief: a board's title field, the first thing under its index. Set
 * the way a printed grid opens a section: the board's name very large and
 * light on the left (columns 1 to 6), what it's for beside it in the large
 * size (columns 7 to 12), and a few small facts under the name (its number
 * among the boards, how many entries). The field is always the same height
 * (--title-field-height, the hang line), so every board's work starts at
 * the same depth. With a tag picked, the tag takes the name's place and its
 * description the brief's.
 *
 * The text is the board's own description (the brief assistants read), so it
 * is written in one place, as plain text (PlainText). A long one is cut to
 * fit the field; "read all" opens it to its full length.
 * Used by BoardPage, above the board's controls.
 */

import { useLayoutEffect, useRef, useState } from "react";
import { PlainText } from "../../components/PlainText";

interface Props {
  /** The large words: the board's name, or a picked tag. */
  name: string;
  /** A small caption over the brief ("about this board", "tagged"). */
  label: string;
  text: string;
  /** Small facts under the name, each on its own caption line. */
  facts?: string[];
}

export function BoardBrief({ name, label, text, facts = [] }: Props) {
  const [open, setOpen] = useState(false);
  const [cut, setCut] = useState(false);
  const textRef = useRef<HTMLDivElement>(null);

  // Offer "read all" only when the text doesn't fit; checked again as the field resizes.
  useLayoutEffect(() => {
    const element = textRef.current;
    if (!element || open) return;
    const check = () => setCut(element.scrollHeight > element.clientHeight + 1);
    check();
    const observer = new ResizeObserver(check);
    observer.observe(element);
    return () => observer.disconnect();
  }, [text, open]);

  return (
    <header className={open ? "title-field board-brief is-open" : "title-field board-brief"}>
      <div className="board-brief-name">
        <h1 className="display">{name}</h1>
        {facts.length > 0 && (
          <p className="board-brief-facts">
            {facts.map((fact) => (
              <span key={fact}>{fact}</span>
            ))}
          </p>
        )}
      </div>
      <div className="board-brief-about">
        <span className="board-brief-label">{label}</span>
        <div ref={textRef} className="board-brief-text">
          <PlainText text={text} />
        </div>
        {(cut || open) && (
          <button type="button" className="square quiet board-brief-more" onClick={() => setOpen(!open)}>
            {open ? "less" : "read all"}
          </button>
        )}
      </div>
    </header>
  );
}
