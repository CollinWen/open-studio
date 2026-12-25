/**
 * CommentList: comments as a Ledger: the entry each is on (a link to its
 * thread, /entry/<id>#comments, where the owner answers), then a caption
 * (who, what, when: CommentCaption) over the comment's first lines, then
 * its board. An open question, waiting on the owner, is set in full ink.
 * With `view` "grid", each comment is a card instead (StudioCard): the
 * entry it's on, the caption, then the comment, opening its thread.
 * A question asked about no entry yet has an entry titled as the question
 * (comments/service.py ask_question), so its words show once, as the title.
 *
 * Given `onAnswered`, an open question in the rows can be answered where it
 * stands: "reply" opens the thread's own reply field (CommentForm) under it;
 * once sent, the row says so ("answered just now") and is no longer set as
 * waiting, and onAnswered lets the page update its count. While it's being
 * answered, the question is shown whole, not cut to its first lines.
 *
 * Used by CommentIndex (the studio's comments), AssistantActivity and RunDetail.
 * Looks: .comment-said in styles/comments.css.
 */

import { useState } from "react";
import { Link } from "react-router-dom";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import type { Comment } from "../../types/comment";
import { CommentForm } from "../entries/CommentForm";
import { CommentCaption } from "../entries/CommentCaption";
import { describeComment } from "../entries/describeComment";
import { useRunsNow } from "../entries/runsNow";
import { useAssistantDirectory } from "../entries/useAssistantDirectory";
import { boardPath } from "../grid/boardPath";
import { StudioCard, StudioCards } from "./StudioCard";
import type { StudioView } from "./StudioViewChoice";

const COLUMNS = [
  { label: "entry", span: 3 },
  { label: "comment", span: 7 },
  { label: "board", span: 2 },
];

interface Props {
  comments: Comment[];
  empty: string;
  view?: StudioView;
  /** Lets open questions be answered in the list; called after each answer is sent. */
  onAnswered?: () => void;
}

export function CommentList({ comments, empty, view = "rows", onAnswered }: Props) {
  // The question being answered here, and those answered since the list was shown.
  const [replying, setReplying] = useState<string | null>(null);
  const [answered, setAnswered] = useState<string[]>([]);
  const assistants = useAssistantDirectory();
  const runs = useRunsNow({ on: true }) ?? [];

  if (comments.length === 0) return <p className="quiet">{empty}</p>;
  if (view === "grid")
    return (
      <StudioCards>
        {comments.map((comment) => (
          <StudioCard key={comment.id} to={`/entry/${comment.entry_id}#comments`} title={comment.entry_title}>
            <span className={comment.open ? "entry-mark" : "quiet"}>
              {describeComment(comment)} · {comment.entry_board}
            </span>
            {!repeatsTitle(comment) && <span className="entry-card-why">{comment.text}</span>}
          </StudioCard>
        ))}
      </StudioCards>
    );
  return (
    <Ledger columns={COLUMNS}>
      {comments.map((comment) => {
        const justAnswered = answered.includes(comment.id);
        const waiting = comment.open && !justAnswered;
        return (
          <LedgerRow
            key={comment.id}
            className={waiting ? "is-open" : undefined}
            cells={[
              <Link to={`/entry/${comment.entry_id}#comments`} className="is-underlined">
                {comment.entry_title}
              </Link>,
              <>
                <span className="comment-said ledger-note">
                  <CommentCaption comment={justAnswered ? { ...comment, open: false } : comment} assistants={assistants} runs={runs} />
                  {justAnswered && " · answered just now"}
                </span>
                {!repeatsTitle(comment) && (
                  <span className={`comment-text ledger-note${replying === comment.id ? " is-whole" : ""}`}>
                    {comment.text}
                  </span>
                )}
                {waiting && onAnswered && replying !== comment.id && (
                  <span className="ledger-note word-list">
                    <button type="button" className="square quiet" onClick={() => setReplying(comment.id)}>
                      reply
                    </button>
                  </span>
                )}
                {replying === comment.id && (
                  <CommentForm
                    entryId={comment.entry_id}
                    replyTo={comment.id}
                    onSent={() => {
                      setAnswered((done) => [...done, comment.id]);
                      setReplying(null);
                      onAnswered?.();
                    }}
                    onCancel={() => setReplying(null)}
                  />
                )}
              </>,
              <Link to={boardPath(comment.entry_board)} className="quiet">
                {comment.entry_board}
              </Link>,
            ]}
          />
        );
      })}
    </Ledger>
  );
}

/** True when the comment's words are its entry's title (a question that made its own entry). */
function repeatsTitle(comment: Comment): boolean {
  return comment.text.trim() === comment.entry_title.trim();
}
