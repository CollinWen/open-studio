/**
 * FramedSection: one part of a page held in a frame (a thin line around
 * plain paper, as a card is framed), with a small caption at its top and,
 * on the same line at the far end, the few words that act on it ("change",
 * a plus). Its `id` lets the page link to it (#triggers).
 *
 * Used where a page gathers several kinds of thing in one place (an
 * assistant's page). Looks: .framed-section in styles/page.css.
 */

import type { ReactNode } from "react";

interface Props {
  id?: string;
  caption: ReactNode;
  actions?: ReactNode;
  children?: ReactNode;
}

export function FramedSection({ id, caption, actions, children }: Props) {
  return (
    <section id={id} className="framed-section">
      <header className="framed-section-head">
        <h2 className="framed-section-caption">{caption}</h2>
        {actions && <div className="word-list">{actions}</div>}
      </header>
      {children}
    </section>
  );
}
