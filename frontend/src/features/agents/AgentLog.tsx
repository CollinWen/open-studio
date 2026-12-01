/**
 * AgentLog: what agents wrote about their work, newest first, as a Ledger.
 * Each line: when; then a short sentence saying who did what and where
 * ("scout found something on graphics") over what it wrote; then the entry
 * it's about, linked by name. A line addressed to teammates (@name) says
 * whom, each linked to their inbox (?mentioning=), and a line that was
 * answered links to its replies (?reply_to=); a reply says "replied".
 * Questions are set in full ink.
 *
 * Used by AgentsPage ("log"), which loads the lines a page at a time.
 */

import { Link } from "react-router-dom";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import type { LogLine } from "../../types/agent";
import { boardPath } from "../grid/boardPath";
import { formatTimeAgo } from "./formatTimeAgo";

const COLUMNS = [
  { label: "when", span: 3 },
  { label: "what they wrote", span: 6 },
  { label: "entry", span: 3 },
];

/** Each kind of line, said as what the agent did. */
const SAID: Record<LogLine["type"], string> = {
  plan: "made a plan",
  thought: "had a thought",
  finding: "found something",
  question: "asked you",
  status: "changed its status",
};

/** A question to teammates is asked of them, not of you; a reply says so. */
function saidOf(line: LogLine) {
  if (line.reply_to) return "replied";
  if (line.type === "question" && line.mentions.some((name) => name !== "owner")) return "asked";
  return SAID[line.type];
}

export function AgentLog({ lines, narrowed }: { lines: LogLine[]; narrowed: boolean }) {
  if (lines.length === 0) return <p className="quiet">{narrowed ? "No lines match that." : "Nothing logged yet."}</p>;

  return (
    <Ledger columns={COLUMNS}>
      {lines.map((line) => (
        <LedgerRow
          key={line.id}
          className={`log-line is-${line.type}`}
          cells={[
            <span className="quiet">{formatTimeAgo(line.created_at)}</span>,
            <>
              <span className="log-line-said">
                <Link to={`/agents?agent=${line.agent}`}>{line.agent}</Link> {saidOf(line)}
                {line.board && (
                  <>
                    {" on "}
                    <Link to={boardPath(line.board)}>{line.board}</Link>
                  </>
                )}
                {line.mentions.length > 0 && (
                  <>
                    {", to "}
                    {line.mentions.map((name, index) => (
                      <span key={name}>
                        {index > 0 && ", "}
                        <Link to={`/agents?mentioning=${name}`}>@{name}</Link>
                      </span>
                    ))}
                  </>
                )}
              </span>
              <span className="log-line-text">{line.text}</span>
              {line.replies > 0 && (
                <Link to={`/agents?reply_to=${line.id}`} className="log-line-said">
                  {line.replies === 1 ? "1 reply" : `${line.replies} replies`}
                </Link>
              )}
            </>,
            line.entry_id && line.entry_title && (
              <Link to={`/entry/${line.entry_id}`} className="is-underlined">
                {line.entry_title}
              </Link>
            ),
          ]}
        />
      ))}
    </Ledger>
  );
}
