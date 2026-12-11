/**
 * BoardBrief: a board's title field, the first thing under its index. Set
 * the way a printed grid opens a section: the board's name very large and
 * light on the left (columns 1 to 6), what it's for beside it in the large
 * size (columns 7 to 12), and a few small facts under the name (how many
 * entries). The field is always the same height
 * (--title-field-height, the hang line), so every board's work starts at
 * the same depth. With a tag picked, the tag takes the name's place and its
 * description the brief's.
 *
 * The text is the board's own description (the brief assistants read), so it
 * is written in one place, as plain text (PlainText). A long one is cut to
 * as many whole lines as the field holds at the window's size (so zooming
 * in never spills it over the controls); "read all" opens it to its full
 * length.
 * Used by BoardPage, above the board's controls.
 */

import { useLayoutEffect, useRef, useState, type CSSProperties } from "react";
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
  const [lines, setLines] = useState<number | null>(null);
  const aboutRef = useRef<HTMLDivElement>(null);
  const textRef = useRef<HTMLDivElement>(null);
  const moreRef = useRef<HTMLButtonElement>(null);

  // Fit the text to the field: as many whole lines as fit under its caption,
  // leaving room for "read all" when it doesn't all fit. Checked again as the
  // field resizes (a window resized or zoomed).
  useLayoutEffect(() => {
    const about = aboutRef.current;
    const element = textRef.current;
    if (!about || !element || open) return;
    const fit = () => {
      const line = parseFloat(getComputedStyle(element).lineHeight);
      // Everything above the text (the field's padding and the caption).
      const above = element.getBoundingClientRect().top - about.getBoundingClientRect().top;
      const room = about.clientHeight - above - parseFloat(getComputedStyle(about).paddingBottom);
      element.style.webkitLineClamp = "none";
      const whole = Math.round(element.scrollHeight / line);
      element.style.webkitLineClamp = "";
      if (whole * line <= room) return setLines(null);
      const more = moreRef.current ? moreRef.current.offsetHeight + parseFloat(getComputedStyle(moreRef.current).marginTop) : line;
      setLines(Math.max(1, Math.floor((room - more) / line)));
    };
    fit();
    const observer = new ResizeObserver(fit);
    observer.observe(about);
    return () => observer.disconnect();
  }, [text, open]);

  const cut = lines !== null;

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
      <div ref={aboutRef} className="board-brief-about">
        <span className="board-brief-label">{label}</span>
        <div
          ref={textRef}
          className="board-brief-text"
          style={cut && !open ? ({ "--brief-lines": lines } as CSSProperties) : undefined}
        >
          <PlainText text={text} />
        </div>
        {(cut || open) && (
          <button ref={moreRef} type="button" className="square quiet board-brief-more" onClick={() => setOpen(!open)}>
            {open ? "less" : "read all"}
          </button>
        )}
      </div>
    </header>
  );
}
