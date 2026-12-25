/**
 * AssistantActivity: the "activity" frame of an assistant's page, what it has
 * been doing, latest first: now (paused, idle, or each open run linked by its
 * status, with how it stands), then its latest runs (RunList, open ones first) and its latest
 * comments (CommentList), each with a link to all of them.
 *
 * Used by AssistantDetail, which passes its runs; this loads its comments.
 */

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchComments } from "../../api/commentsApi";
import { PageSection } from "../../components/PageSection";
import type { Assistant } from "../../types/assistant";
import type { Comment } from "../../types/comment";
import type { Run } from "../../types/run";
import { describeRunMoment, isGoing, isLive, runPhase } from "../entries/runPhase";
import { RunStateMark } from "../entries/RunStateMark";
import { CommentList } from "./CommentList";
import { countRuns } from "./countRuns";
import { RunList } from "./RunList";

// How many of its runs and comments it shows; the rest are a link away.
const LATEST = 5;

interface Props {
  assistant: Assistant;
  assistants: Assistant[];
  /** Its runs, newest first, and those of them still live. */
  runs: Run[];
  live: Run[];
}

export function AssistantActivity({ assistant, assistants, runs, live }: Props) {
  const [comments, setComments] = useState<Comment[] | null>(null);
  const name = encodeURIComponent(assistant.name);
  const liveFirst = [...runs].sort((a, b) => Number(isLive(b)) - Number(isLive(a)));

  useEffect(() => {
    fetchComments({ assistant: assistant.name })
      .then(setComments)
      .catch(() => setComments([]));
  }, [assistant.name]);

  return (
    <PageSection id="activity" caption={assistant.active ? `Activity (${live.filter(isGoing).length} going)` : "Activity (paused)"}>
      <div className="setup-facts">
        <div className="fact">
          <span className="fact-caption">now</span>
          {!assistant.active ? (
            <p>Paused: its runs can't reach the studio, and nothing starts one.</p>
          ) : live.length === 0 ? (
            <p className="quiet">Idle: it has no open run.</p>
          ) : (
            live.map((run) => (
              <p key={run.id}>
                <RunStateMark phase={runPhase(run)} />{" "}
                <Link to={`/studio/runs/${run.id}`}>{run.status || "no status yet"}</Link>
                <span className="quiet"> · {describeRunMoment(run)}</span>
              </p>
            ))
          )}
        </div>
        <div className="fact">
          <span className="fact-caption word-list">
            runs ({countRuns(runs)})
            {runs.length > LATEST && (
              <Link to={`/studio/runs?assistant=${name}`} className="square">
                all {countRuns(runs)}
              </Link>
            )}
          </span>
          {runs.length ? <RunList runs={liveFirst.slice(0, LATEST)} assistants={assistants} compact ofOne /> : <p className="fact-note">None yet.</p>}
        </div>
        <div className="fact">
          <span className="fact-caption word-list">
            comments{comments ? ` (${comments.length}${comments.length === 50 ? "+" : ""})` : ""}
            {comments && comments.length > LATEST && (
              <Link to={`/studio/comments?show=all&assistant=${name}`} className="square">
                all
              </Link>
            )}
          </span>
          {comments && <CommentList comments={comments.slice(0, LATEST)} empty="It hasn't commented on anything yet." />}
        </div>
      </div>
    </PageSection>
  );
}
