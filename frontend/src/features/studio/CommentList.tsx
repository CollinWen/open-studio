/**
 * CommentList: comments as a Ledger: the entry each is on (a link to its
 * thread, /entry/<id>#comments, where the owner answers), then a caption
 * (who, what, when: describeComment) over the comment's first lines, then
 * its board. An open question, waiting on the owner, is set in full ink.
 *
 * Used by CommentIndex (the studio's comments), AgentDetail and RunDetail.
 * Looks: .comment-said in styles/comments.css.
 */

import { Link } from "react-router-dom";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import { markdownToPlainText } from "../../components/markdownParser";
import type { Comment } from "../../types/comment";
import { describeComment } from "../entries/describeComment";
import { boardPath } from "../grid/boardPath";

const COLUMNS = [
  { label: "entry", span: 3 },
  { label: "comment", span: 7 },
  { label: "board", span: 2 },
];

export function CommentList({ comments, empty }: { comments: Comment[]; empty: string }) {
  if (comments.length === 0) return <p className="quiet">{empty}</p>;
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
              <span className="comment-text ledger-note">{markdownToPlainText(comment.text)}</span>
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
