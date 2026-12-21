/**
 * Icon: the site's few marks that aren't words, drawn as thin lines in the
 * ink color so they sit with the rules and type: "caret" (opens and closes
 * a control band's extra lines; turns a quarter when open), "plus" (add),
 * "close" (a thin ×, in the corner of the entry form) and "rows" (three
 * lines: the board's rows view, beside the picture-size dots), "carousel"
 * (a frame with the edges of its neighbours: the board's sideways view) and
 * "settings" (a cog, at the end of the studio's section line).
 * Always inside a button or link that carries the words for screen readers.
 *
 * Looks: .icon in styles/controls.css (line width, size, the caret's turn).
 */

export type IconName = "caret" | "plus" | "close" | "rows" | "carousel" | "settings";

// Drawn on a 16 × 16 square, as open strokes.
const STROKES: Record<IconName, string> = {
  caret: "M6 3.5 L10.5 8 L6 12.5",
  plus: "M8 2.5 V13.5 M2.5 8 H13.5",
  close: "M3.5 3.5 L12.5 12.5 M12.5 3.5 L3.5 12.5",
  rows: "M2.5 4 H13.5 M2.5 8 H13.5 M2.5 12 H13.5",
  carousel: "M5 3.5 H11 V12.5 H5 Z M2 5 V11 M14 5 V11",
  settings:
    "M12.59 6.27 L14.31 6.45 L14.31 9.55 L12.59 9.73 L12.46 10.02 L13.56 11.37 L11.37 13.56 L10.02 12.46 L9.73 12.59 L9.55 14.31 L6.45 14.31 L6.27 12.59 L5.98 12.46 L4.63 13.56 L2.44 11.37 L3.54 10.02 L3.41 9.73 L1.69 9.55 L1.69 6.45 L3.41 6.27 L3.54 5.98 L2.44 4.63 L4.63 2.44 L5.98 3.54 L6.27 3.41 L6.45 1.69 L9.55 1.69 L9.73 3.41 L10.02 3.54 L11.37 2.44 L13.56 4.63 L12.46 5.98 Z M10.2 8 A2.2 2.2 0 1 0 5.8 8 A2.2 2.2 0 1 0 10.2 8 Z",
};

export function Icon({ name }: { name: IconName }) {
  return (
    <svg className={`icon icon-${name}`} viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      <path d={STROKES[name]} />
    </svg>
  );
}
