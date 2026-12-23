/**
 * StudioNow: the studio's "now" ( /studio ): what needs the owner, first,
 * in three sections a line apart, each counted and linking to its full list:
 *
 *   waiting on you   the newest questions nobody has answered, each
 *                    answerable right here (all: comments)
 *   working now      the runs still live, with what each says it's doing
 *   ended quietly    runs that ended in the last week without a summary
 *                    (ran out, or finished saying nothing): worth a look
 *
 * Built from what the studio already loads (the runs, the waiting count)
 * plus the newest few open questions, asked for alone; the studio mark holds
 * the screen until those are in, so "now" arrives whole. Used by StudioPage,
 * which updates the waiting count when a question is answered (onAnswered).
 */

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchComments } from "../../api/commentsApi";
import { LabelRow } from "../../components/LabelRow";
import { LoadingMark } from "../../components/LoadingMark";
import { PageSection } from "../../components/PageSection";
import type { Comment } from "../../types/comment";
import type { Run } from "../../types/run";
import { CommentList } from "./CommentList";
import { isLive } from "./describeRunState";
import { RunList } from "./RunList";

// How many of each it shows; the rest are a link away.
const SHOWN = 5;
// How far back "ended quietly" looks.
const QUIET_DAYS = 7;

interface Props {
  runs: Run[];
  waiting: number | null;
  /** Called after a question is answered here. */
  onAnswered: () => void;
}

export function StudioNow({ runs, waiting, onAnswered }: Props) {
  const [questions, setQuestions] = useState<Comment[] | null>(null);

  useEffect(() => {
    fetchComments({ open: true, limit: SHOWN })
      .then(setQuestions)
      .catch(() => setQuestions([]));
  }, []);

  const live = runs.filter(isLive);
  const since = Date.now() - QUIET_DAYS * 24 * 60 * 60 * 1000;
  const quiet = runs.filter((run) => !isLive(run) && !run.summary.trim() && Date.parse(endedAt(run)) >= since);

  // The studio mark holds the screen until the questions are in too, so "now" arrives whole
  // instead of showing short and then pushing everything (the footer included) down.
  if (questions === null) return <LoadingMark />;

  return (
    <LabelRow wide>
      <div className="studio-now">
        <PageSection
          id="waiting"
          caption={`Waiting on you (${waiting ?? "…"})`}
          actions={
            <Link to="/studio/comments" className="square quiet">
              all
            </Link>
          }
        >
          <CommentList comments={questions} empty="Nothing is waiting on you." onAnswered={onAnswered} />
        </PageSection>
        <PageSection
          id="working"
          caption={`Working now (${live.length})`}
          actions={
            <Link to="/studio/runs" className="square quiet">
              all runs
            </Link>
          }
        >
          {live.length ? <RunList runs={live.slice(0, SHOWN)} compact middle="status" /> : <p className="quiet">No run is working.</p>}
        </PageSection>
        <PageSection id="quiet" caption={`Ended without a summary this week (${quiet.length})`}>
          {quiet.length ? (
            <RunList runs={quiet.slice(0, SHOWN)} compact />
          ) : (
            <p className="quiet">Every run this week left a summary.</p>
          )}
        </PageSection>
      </div>
    </LabelRow>
  );
}

/** When a run that isn't live ended: when it finished, or else when its token ran out. */
function endedAt(run: Run): string {
  return run.finished_at ?? run.expires_at;
}
