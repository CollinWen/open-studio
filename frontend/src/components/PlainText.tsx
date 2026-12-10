/**
 * PlainText: text written in a TextEditor, shown as the studio's running
 * text exactly as it was typed. A blank line starts a new paragraph, a
 * single line break stays a line break, and a web address (http or https)
 * becomes a link that opens in a new tab. Nothing else is read as
 * formatting: what you type is what's shown. Anything with structure
 * (headings, tables, diagrams) belongs in a write-up.
 *
 * Draws React elements, never HTML strings, so nothing typed can run. Used
 * by the entry page's notes, comments, a board's brief and a run's page.
 * Looks: .plain-text in styles/base.css.
 */

import { Fragment, type ReactNode } from "react";

// A web address, without the punctuation that usually ends the sentence around it.
const WEB_ADDRESS = /https?:\/\/[^\s<>]*[^\s<>.,;:!?'")\]]/g;

interface Props {
  text: string;
  className?: string;
}

export function PlainText({ text, className }: Props) {
  const paragraphs = text.replace(/\r\n?/g, "\n").trim().split(/\n\s*\n/);
  return (
    <div className={className ? `plain-text ${className}` : "plain-text"}>
      {paragraphs.map((paragraph, key) => (
        <p key={key}>{linkWebAddresses(paragraph)}</p>
      ))}
    </div>
  );
}

function linkWebAddresses(text: string): ReactNode[] {
  const pieces: ReactNode[] = [];
  let last = 0;
  for (const match of text.matchAll(WEB_ADDRESS)) {
    const at = match.index ?? 0;
    if (at > last) pieces.push(<Fragment key={last}>{text.slice(last, at)}</Fragment>);
    pieces.push(
      <a key={at} href={match[0]} className="is-underlined" target="_blank" rel="noopener noreferrer">
        {match[0]}
      </a>,
    );
    last = at + match[0].length;
  }
  if (last < text.length) pieces.push(<Fragment key={last}>{text.slice(last)}</Fragment>);
  return pieces;
}
