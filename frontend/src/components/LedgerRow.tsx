/**
 * LedgerRow: one line of a Ledger, one cell per column. Given `to`, the
 * whole line is a link (shaded as one when pointed at). Extra classes
 * fade it (.is-faded) or let it rise in (.is-arriving, with --arrive-order).
 *
 * A `tall` row holds a few lines in each cell instead of one, and its cells
 * may hold links of their own: the row's own link (named by `label`) lies
 * over the whole line, under them.
 */

import { useContext, type CSSProperties, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { LedgerSpans } from "./Ledger";

interface Props {
  cells: ReactNode[];
  to?: string;
  /** Several lines to a cell, with room around them. */
  tall?: boolean;
  /** What a tall row's link opens, for screen readers. */
  label?: string;
  className?: string;
  style?: CSSProperties;
}

export function LedgerRow({ cells, to, tall = false, label, className, style }: Props) {
  const spans = useContext(LedgerSpans);
  const classes = ["ledger-row", to && "is-link", tall && "is-tall", className].filter(Boolean).join(" ");
  const content = cells.map((cell, index) => (
    <div key={index} className="ledger-cell" style={{ "--span": spans[index] } as CSSProperties}>
      {cell}
    </div>
  ));

  if (to && tall)
    return (
      <div className={classes} style={style}>
        <Link to={to} className="ledger-row-open" aria-label={label} />
        {content}
      </div>
    );
  return to ? (
    <Link to={to} className={classes} style={style}>
      {content}
    </Link>
  ) : (
    <div className={classes} style={style}>
      {content}
    </div>
  );
}
