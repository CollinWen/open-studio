/**
 * AssistantActivity: the "activity" frame of an assistant's page, what it has
 * been doing, latest first: now (paused, idle, or each live run linked by its
 * status), then its latest runs (RunList, live ones first) and its latest
 * comments (CommentList), each with a link to all of them.
 *
 * Used by AssistantDetail, which passes its runs; this loads its comments.
 */

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchComments } from "../../api/commentsApi";
import { FramedSection } from "../../components/FramedSection";
import type { Assistant } from "../../types/assistant";
import type { Comment } from "../../types/comment";
import type { Run } from "../../types/run";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { CommentList } from "./CommentList";
import { isLive } from "./describeRunState";
import { countRuns } from "./countRuns";
import { RunList } from "./RunList";

// How many of its runs and comments it shows; the rest are a link away.
const LATEST = 5;

interface Props {
  assistant: Assistant;
  /** Its runs, newest first, and those of them still live. */
  runs: Run[];
  live: Run[];
}

export function AssistantActivity({ assistant, runs, live }: Props) {
  const [comments, setComments] = useState<Comment[] | null>(null);
  const name = encodeURIComponent(assistant.name);
  const liveFirst = [...runs].sort((a, b) => Number(isLive(b)) - Number(isLive(a)));

  useEffect(() => {
    fetchComments({ assistant: assistant.name })
      .then(setComments)
      .catch(() => setComments([]));
  }, [assistant.name]);

  return (
    <FramedSection id="activity" caption={assistant.active ? `Activity (${live.length} running)` : "Activity (paused)"}>
      <div className="studio-form">
        {!assistant.active ? (
          <p>Paused: its runs can't reach the studio, and nothing starts one.</p>
        ) : live.length === 0 ? (
          <p className="quiet">Idle: no run is working.</p>
        ) : (
          live.map((run) => (
            <p key={run.id}>
              <Link to={`/studio/runs/${run.id}`} className="is-underlined">
                {run.status || run.state}
              </Link>
              <span className="quiet"> · started {formatTimeAgo(run.started_at ?? run.created_at)}</span>
            </p>
          ))
        )}
        <div className="fact-lines">
          <p className="word-list">
            <span className="quiet">runs ({countRuns(runs)})</span>
            {runs.length > LATEST && (
              <Link to={`/studio/runs?assistant=${name}`} className="square quiet">
                all {countRuns(runs)}
              </Link>
            )}
          </p>
          {runs.length ? <RunList runs={liveFirst.slice(0, LATEST)} compact /> : <p className="quiet">None yet.</p>}
        </div>
        <div className="fact-lines">
          <p className="word-list">
            <span className="quiet">comments{comments ? ` (${comments.length}${comments.length === 50 ? "+" : ""})` : ""}</span>
            {comments && comments.length > LATEST && (
              <Link to={`/studio/comments?show=all&assistant=${name}`} className="square quiet">
                all
              </Link>
            )}
          </p>
          {comments && <CommentList comments={comments.slice(0, LATEST)} empty="It hasn't commented on anything yet." />}
        </div>
      </div>
    </FramedSection>
  );
}
