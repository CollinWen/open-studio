/**
 * PageSection: one part of a page, opened by a hairline over it (as a
 * card of words is), with a small caption at its top and,
 * on the same line at the far end, the few words that act on it ("change",
 * a plus). Its `id` lets the page link to it (#triggers).
 *
 * Used where a page gathers several kinds of thing in one place (an
 * assistant's page, the studio's settings). Looks: .page-section in styles/page.css.
 */

import type { ReactNode } from "react";

interface Props {
  id?: string;
  caption: ReactNode;
  actions?: ReactNode;
  children?: ReactNode;
}

export function PageSection({ id, caption, actions, children }: Props) {
  return (
    <section id={id} className="page-section">
      <header className="page-section-head">
        <h2 className="page-section-caption">{caption}</h2>
        {actions && <div className="word-list">{actions}</div>}
      </header>
      {children}
    </section>
  );
}
