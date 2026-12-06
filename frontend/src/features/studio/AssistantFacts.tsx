/**
 * AssistantFacts: the narrow column of an assistant's page, staying in view
 * as you scroll, like an entry's wall label. Its facts (id, when it was
 * last seen, its boards, add-ons and skills, and who leads it or what it
 * leads), then the page's parts as links (now · what it's for · lead ·
 * triggers · runs · comments · AGENTS.md), each jumping to its frame.
 *
 * Used by AssistantDetail.
 */

import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import type { Assistant } from "../../types/assistant";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { boardPath } from "../grid/boardPath";

/** The page's parts, by the id of each frame, with what the link says. */
export const ASSISTANT_PARTS = [
  ["now", "now"],
  ["manifest", "what it's for"],
  ["lead", "lead"],
  ["triggers", "triggers"],
  ["runs", "runs"],
  ["comments", "comments"],
  ["agents-md", "AGENTS.md"],
] as const;

interface Props {
  assistant: Assistant;
}

export function AssistantFacts({ assistant }: Props) {
  const facts: [string, ReactNode][] = [
    ["Id", assistant.id],
    ["Last seen", assistant.last_seen_at ? formatTimeAgo(assistant.last_seen_at) : "never"],
    [
      "Boards",
      assistant.boards.length ? (
        <span className="word-list">
          {assistant.boards.map((slug) => (
            <Link key={slug} to={boardPath(slug)} className="is-underlined">
              {slug}
            </Link>
          ))}
        </span>
      ) : (
        "none yet"
      ),
    ],
    ["Add-ons", assistant.addons.join(", ") || "none"],
    ["Skills", assistant.skills.join(", ") || "only the studio's own"],
    ...(assistant.lead ? [["Leads", assistant.lead_boards.join(", ") || "no boards yet"] as [string, ReactNode]] : []),
    ...(assistant.led_by ? [["Led by", assistant.led_by] as [string, ReactNode]] : []),
  ];

  return (
    <aside className="entry-aside">
      <dl className="fact-list">
        {facts.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
        <div>
          <dt>On this page</dt>
          <dd>
            <nav className="fact-lines" aria-label={`${assistant.name}'s page`}>
              {ASSISTANT_PARTS.map(([id, label]) => (
                <a key={id} href={`#${id}`}>
                  {label}
                </a>
              ))}
            </nav>
          </dd>
        </div>
      </dl>
    </aside>
  );
}
