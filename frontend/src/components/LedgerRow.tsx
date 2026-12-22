/**
 * LedgerRow: one line of a Ledger, one cell per column. Given `to`, the
 * whole line is a link (shaded as one when pointed at). Extra classes
 * fade it (.is-faded) or let it rise in (.is-arriving, with --arrive-order).
 * An `action` (a word that does something to the row's thing without
 * opening it, such as "start a run") is drawn at the row's far end, over a
 * column the list leaves empty for it, outside the row's link.
 */

import { useContext, type CSSProperties, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { LedgerSpans } from "./Ledger";

interface Props {
  cells: ReactNode[];
  to?: string;
  className?: string;
  style?: CSSProperties;
  /** A word that acts without opening the row, at its far end, outside its link. */
  action?: ReactNode;
}

export function LedgerRow({ cells, to, className, style, action }: Props) {
  const spans = useContext(LedgerSpans);
  const classes = ["ledger-row", to && "is-link", className].filter(Boolean).join(" ");
  const content = cells.map((cell, index) => (
    <div key={index} className="ledger-cell" style={{ "--span": spans[index] } as CSSProperties}>
      {cell}
    </div>
  ));

  const row = to ? (
    <Link to={to} className={classes} style={style}>
      {content}
    </Link>
  ) : (
    <div className={classes} style={style}>
      {content}
    </div>
  );
  if (!action) return row;
  return (
    <div className="ledger-row-with-action">
      {row}
      <div className="ledger-row-action">{action}</div>
    </div>
  );
}
