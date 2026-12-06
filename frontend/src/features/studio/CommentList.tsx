/**
 * CommentList: comments as a Ledger: the entry each is on (a link to its
 * thread, /entry/<id>#comments, where the owner answers), then a caption
 * (who, what, when: describeComment) over the comment's first lines, then
 * its board. An open question, waiting on the owner, is set in full ink.
 * With `view` "grid", each comment is a card instead (StudioCard): the
 * entry it's on, the caption, then the comment, opening its thread.
 * A question asked about no entry yet has an entry titled as the question
 * (comments/service.py ask_question), so its words show once, as the title.
 *
 * Used by CommentIndex (the studio's comments), AssistantActivity and RunDetail.
 * Looks: .comment-said in styles/comments.css.
 */

import { Link } from "react-router-dom";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import { markdownToPlainText } from "../../components/markdownParser";
import type { Comment } from "../../types/comment";
import { describeComment } from "../entries/describeComment";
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
}

export function CommentList({ comments, empty, view = "rows" }: Props) {
  if (comments.length === 0) return <p className="quiet">{empty}</p>;
  if (view === "grid")
    return (
      <StudioCards>
        {comments.map((comment) => (
          <StudioCard key={comment.id} to={`/entry/${comment.entry_id}#comments`} title={comment.entry_title}>
            <span className={comment.open ? "entry-mark" : "quiet"}>
              {describeComment(comment)} · {comment.entry_board}
            </span>
            {!repeatsTitle(comment) && <span className="entry-card-why">{markdownToPlainText(comment.text)}</span>}
          </StudioCard>
        ))}
      </StudioCards>
    );
  return (
    <Ledger columns={COLUMNS}>
      {comments.map((comment) => (
        <LedgerRow
          key={comment.id}
          className={comment.open ? "is-open" : undefined}
          cells={[
            <Link to={`/entry/${comment.entry_id}#comments`} className="is-underlined">
              {comment.entry_title}
            </Link>,
            <>
              <span className="comment-said ledger-note">{describeComment(comment)}</span>
              {!repeatsTitle(comment) && (
                <span className="comment-text ledger-note">{markdownToPlainText(comment.text)}</span>
              )}
            </>,
            <Link to={boardPath(comment.entry_board)} className="quiet">
              {comment.entry_board}
            </Link>,
          ]}
        />
      ))}
    </Ledger>
  );
}

/** True when the comment's words are its entry's title (a question that made its own entry). */
function repeatsTitle(comment: Comment): boolean {
  return markdownToPlainText(comment.text).trim() === comment.entry_title.trim();
}
