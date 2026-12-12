/**
 * PlainText: text written in a TextEditor, shown as the studio's running
 * text exactly as it was typed. A blank line starts a new paragraph, a
 * single line break stays a line break, and a web address (http or https)
 * becomes a link that opens in a new tab. Nothing else is read as
 * formatting: what you type is what's shown. Anything with structure
 * (headings, tables, diagrams) belongs in a write-up. Given renderMention,
 * each "@name" (as the backend reads a mention: not inside a word or an
 * email address) is drawn by it instead, so a page can make it a link.
 *
 * Draws React elements, never HTML strings, so nothing typed can run. Used
 * by the entry page's notes, comments (with their mentions), a board's
 * brief and a run's page.
 * Looks: .plain-text in styles/base.css.
 */

import { Fragment, type ReactNode } from "react";

// A web address, without the punctuation that usually ends the sentence around it.
const WEB_ADDRESS = /https?:\/\/[^\s<>]*[^\s<>.,;:!?'")\]]/g;
// "@" and a name, as backend/app/features/comments/mentions.py reads one.
const MENTION = /(?<![\w.@])@([a-z0-9][a-z0-9-]{0,39})/gi;

type RenderMention = (name: string) => ReactNode;

interface Props {
  text: string;
  className?: string;
  /** Draws one "@name" (name lowercase, without the "@"); leave out to keep mentions as typed. */
  renderMention?: RenderMention;
}

export function PlainText({ text, className, renderMention }: Props) {
  const paragraphs = text.replace(/\r\n?/g, "\n").trim().split(/\n\s*\n/);
  return (
    <div className={className ? `plain-text ${className}` : "plain-text"}>
      {paragraphs.map((paragraph, key) => (
        <p key={key}>{linkWebAddresses(paragraph, renderMention)}</p>
      ))}
    </div>
  );
}

function linkWebAddresses(text: string, renderMention?: RenderMention): ReactNode[] {
  const pieces: ReactNode[] = [];
  let last = 0;
  for (const match of text.matchAll(WEB_ADDRESS)) {
    const at = match.index ?? 0;
    if (at > last) pieces.push(<Fragment key={last}>{drawMentions(text.slice(last, at), renderMention)}</Fragment>);
    pieces.push(
      <a key={at} href={match[0]} className="is-underlined" target="_blank" rel="noopener noreferrer">
        {match[0]}
      </a>,
    );
    last = at + match[0].length;
  }
  if (last < text.length) pieces.push(<Fragment key={last}>{drawMentions(text.slice(last), renderMention)}</Fragment>);
  return pieces;
}

/** Words between web addresses, with each mention drawn by renderMention. */
function drawMentions(text: string, renderMention?: RenderMention): ReactNode[] {
  if (!renderMention) return [text];
  const pieces: ReactNode[] = [];
  let last = 0;
  for (const match of text.matchAll(MENTION)) {
    const at = match.index ?? 0;
    // A trailing hyphen is the sentence's, not the name's (as the backend reads it).
    const name = match[1].replace(/-+$/, "");
    if (at > last) pieces.push(text.slice(last, at));
    pieces.push(<Fragment key={at}>{renderMention(name.toLowerCase())}</Fragment>);
    last = at + name.length + 1;
  }
  if (last < text.length) pieces.push(text.slice(last));
  return pieces;
}
