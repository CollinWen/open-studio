/**
 * AssistantAbout: the "about" part of an assistant's page. A narrow column of facts:
 * its id, what it's doing now (from its live runs, each linked to its page
 * with its status), its last run, when it was last seen, its boards, add-ons
 * and skills; beside a wide one to read: what it's for and its manifest.
 *
 * Used by AssistantDetail.
 */

import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { LabelRow } from "../../components/LabelRow";
import { MarkdownText } from "../../components/MarkdownText";
import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { boardPath } from "../grid/boardPath";
import { describeRunState } from "./describeRunState";

interface Props {
  assistant: Assistant;
  /** Its runs, newest first, and those of them still live. */
  runs: Run[];
  live: Run[];
}

export function AssistantAbout({ assistant, runs, live }: Props) {
  const last = runs.find((run) => !live.includes(run));
  const facts: [string, ReactNode][] = [
    ["Id", assistant.id],
    [
      live.length > 1 ? `Running (${live.length})` : "Doing now",
      !assistant.active ? (
        "paused"
      ) : live.length ? (
        <span className="fact-lines">
          {live.map((run) => (
            <Link key={run.id} to={`/studio/runs/${run.id}`} className="is-underlined">
              {run.status || run.state}
            </Link>
          ))}
        </span>
      ) : (
        <span className="quiet">idle</span>
      ),
    ],
    [
      "Last run",
      last ? (
        <Link to={`/studio/runs/${last.id}`} className="is-underlined">
          {describeRunState(last)}
        </Link>
      ) : (
        <span className="quiet">none yet</span>
      ),
    ],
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
  ];

  return (
    <LabelRow wide>
      <div className="entry-layout">
        <aside className="entry-aside">
          <dl className="fact-list">
            {facts.map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
        </aside>
        <div className="entry-main">
          {assistant.description && <p className="detail-lead">{assistant.description}</p>}
          {assistant.manifest ? (
            <MarkdownText text={assistant.manifest} />
          ) : (
            <p className="quiet">No manifest yet: change it to say what this assistant is for.</p>
          )}
        </div>
      </div>
    </LabelRow>
  );
}
