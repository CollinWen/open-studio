/**
 * SectionLine: the first line of a page's controls, naming what you're
 * looking at, as a small index like the section names of a printed grid:
 * the boards on a board page, the studio's lists. The current one is in
 * full ink, the rest soft. A count (or a few words), when given, follows
 * in brackets. A section may be a mark instead of a word (the studio's
 * settings cog, last on its line), named for screen readers by `name`.
 * Each word is a link, so every section has its own address. `label` is not shown; screen readers hear it as the line's name.
 *
 * It starts a section with a single rule above, or none when it's the
 * first thing under the header's rule (a board page, which has no intro).
 * Anything passed as children sits under the words (a board's assistants).
 * Used by BrowsePanel and StudioPage. Looks: .section-line.
 */

import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { LabelRow } from "./LabelRow";

export interface Section {
  key: string;
  label: ReactNode;
  /** For a section shown as a mark: its name, for screen readers and on pointing. */
  name?: string;
  to: string;
  /** Shown in brackets: a number, or a few words ("2 waiting"). */
  count?: number | string;
}

interface Props {
  label: string;
  sections: Section[];
  current: string;
  rule?: "single" | "none";
  children?: ReactNode;
}

export function SectionLine({ label, sections, current, rule = "single", children }: Props) {
  return (
    <LabelRow rule={rule === "none" ? undefined : rule} className="section-row">
      <nav className="word-list section-line" aria-label={label}>
        {sections.map((section) => (
          <Link
            key={section.key}
            to={section.to}
            className={section.key === current ? "square is-current" : "square quiet"}
            aria-current={section.key === current ? "page" : undefined}
            aria-label={section.name}
            title={section.name}
          >
            {section.label}
            {section.count !== undefined && <span className="section-count"> ({section.count})</span>}
          </Link>
        ))}
      </nav>
      {children}
    </LabelRow>
  );
}
