/**
 * AssistantNow: the "now" frame of an assistant's page: paused, idle, or its
 * live runs, each linked to its page by its status, with its last finished
 * run. While runs are live it says what a change does to them: a change to
 * its settings reaches the runs started after it (each run's sandbox was set
 * up from them when it started), while pausing it, or taking a board away,
 * reaches running ones at once (they're checked on every call).
 *
 * Used by AssistantDetail.
 */

import { Link } from "react-router-dom";
import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { describeRunState } from "./describeRunState";

interface Props {
  assistant: Assistant;
  /** Its runs, newest first, and those of them still live. */
  runs: Run[];
  live: Run[];
}

export function AssistantNow({ assistant, runs, live }: Props) {
  const last = runs.find((run) => !live.includes(run));
  return (
    <>
      {!assistant.active ? (
        <p className="detail-lead">Paused: its runs can't reach the studio, and nothing starts one.</p>
      ) : live.length === 0 ? (
        <p className="detail-lead quiet">Idle: no run is working.</p>
      ) : (
        <div className="fact-lines">
          {live.map((run) => (
            <p key={run.id} className="detail-lead">
              <Link to={`/studio/runs/${run.id}`} className="is-underlined">
                {run.status || run.state}
              </Link>
              <span className="quiet"> · started {formatTimeAgo(run.started_at ?? run.created_at)}</span>
            </p>
          ))}
        </div>
      )}
      <p className="quiet detail-more">
        Last run:{" "}
        {last ? (
          <Link to={`/studio/runs/${last.id}`} className="is-underlined">
            {describeRunState(last)}
          </Link>
        ) : (
          "none yet"
        )}
      </p>
      {live.length > 0 && (
        <p className="quiet detail-more">
          A change to its settings reaches the runs started after it. Pausing it, or taking a board away, stops what
          running ones can do at once.
        </p>
      )}
    </>
  );
}
