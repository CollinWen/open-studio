/**
 * StudioNow: the studio's "now" ( /studio ): what needs the owner, first,
 * in three sections a line apart, each counted and linking to its full list:
 *
 *   waiting on you   the newest questions nobody has answered, each
 *                    answerable right here (all: comments)
 *   going now        the runs working, with what each says it's doing
 *   ended quietly    runs that ended in the last week without a summary
 *                    (ran out, stopped early, or finished saying nothing):
 *                    worth a look
 *
 * Built from what the studio already loads (the runs, the waiting count)
 * plus the newest few open questions, asked for alone, at the same time as
 * the runs rather than after them; the studio mark holds the screen until
 * both are in, so "now" arrives whole. Used by StudioPage,
 * which updates the waiting count when a question is answered (onAnswered).
 */

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchComments } from "../../api/commentsApi";
import { LabelRow } from "../../components/LabelRow";
import { LoadingMark } from "../../components/LoadingMark";
import { PageSection } from "../../components/PageSection";
import type { Comment } from "../../types/comment";
import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { isGoing, lastMoment, runPhase } from "../entries/runPhase";
import { CommentList } from "./CommentList";
import { RunList } from "./RunList";

// How many of each it shows; the rest are a link away.
const SHOWN = 5;
// How far back "ended quietly" looks.
const QUIET_DAYS = 7;

interface Props {
  /** null while the runs are on their way. */
  runs: Run[] | null;
  assistants: Assistant[];
  waiting: number | null;
  /** Called after a question is answered here. */
  onAnswered: () => void;
}

export function StudioNow({ runs, assistants, waiting, onAnswered }: Props) {
  const [questions, setQuestions] = useState<Comment[] | null>(null);

  useEffect(() => {
    fetchComments({ open: true, limit: SHOWN })
      .then(setQuestions)
      .catch(() => setQuestions([]));
  }, []);

  // The studio mark holds the screen until the runs and the questions are both in, so "now" arrives whole
  // instead of showing short and then pushing everything (the footer included) down.
  if (runs === null || questions === null) return <LoadingMark />;

  const going = runs.filter(isGoing);
  const since = Date.now() - QUIET_DAYS * 24 * 60 * 60 * 1000;
  const quiet = runs.filter((run) => !isGoing(run) && runPhase(run) !== "quiet" && !run.summary.trim() && Date.parse(lastMoment(run)) >= since);

  return (
    <LabelRow wide>
      <div className="page-sections">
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
          caption={`Going now (${going.length})`}
          actions={
            <Link to="/studio/runs" className="square quiet">
              all runs
            </Link>
          }
        >
          {going.length ? <RunList runs={going.slice(0, SHOWN)} assistants={assistants} allRuns={runs} compact /> : <p className="quiet">No run is working.</p>}
        </PageSection>
        <PageSection id="quiet" caption={`Ended without a summary this week (${quiet.length})`}>
          {quiet.length ? (
            <RunList runs={quiet.slice(0, SHOWN)} assistants={assistants} allRuns={runs} compact />
          ) : (
            <p className="quiet">Every run this week left a summary.</p>
          )}
        </PageSection>
      </div>
    </LabelRow>
  );
}
