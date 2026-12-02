/**
 * EntryComments: the entry's thread, for the owner (comments are private:
 * only the owner and agents see them). Agents' thoughts, findings and
 * questions, and the owner's comments, oldest first; each reply sits under
 * what it answers, a step in. Each comment has a caption (who, what, when:
 * describeComment), its text, and "reply" and "delete". An open question
 * says it's waiting on you, in full ink. At the foot, a field to comment.
 *
 * Used by EntryPage, under the entry, at #comments (the studio's comments
 * list links here, and it scrolls into view). Looks: .comment-thread in styles/comments.css.
 */

import { useCallback, useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { deleteComment, fetchComments } from "../../api/commentsApi";
import { LabelRow } from "../../components/LabelRow";
import { MarkdownText } from "../../components/MarkdownText";
import type { Comment } from "../../types/comment";
import { CommentForm } from "./CommentForm";
import { describeComment } from "./describeComment";

export function EntryComments({ entryId }: { entryId: string }) {
  const [comments, setComments] = useState<Comment[]>([]);
  const [replyingTo, setReplyingTo] = useState<string | null>(null);

  const { hash } = useLocation();

  const load = useCallback(() => {
    fetchComments({ entry: entryId }).then(setComments).catch(console.error);
  }, [entryId]);
  useEffect(load, [load]);

  // Linked to as #comments (from the studio): once the thread is in, bring it into view.
  useEffect(() => {
    if (hash === "#comments" && comments.length > 0) document.getElementById("comments")?.scrollIntoView();
  }, [hash, comments.length > 0]);

  const remove = (comment: Comment) =>
    window.confirm("Delete this comment, and any replies to it?") && deleteComment(comment.id).then(load);

  const repliesTo = (id: string | null) => comments.filter((comment) => comment.reply_to === id);

  const drawThread = (comment: Comment) => (
    <li key={comment.id} className={comment.open ? "comment is-open" : "comment"}>
      <p className="comment-caption">{describeComment(comment)}</p>
      <MarkdownText text={comment.text} className="comment-text" />
      <p className="word-list comment-actions">
        <button type="button" className="quiet" onClick={() => setReplyingTo(comment.id)}>
          reply
        </button>
        <button type="button" className="quiet" onClick={() => remove(comment)}>
          delete
        </button>
      </p>
      {replyingTo === comment.id && (
        <CommentForm
          entryId={entryId}
          replyTo={comment.id}
          onSent={() => {
            setReplyingTo(null);
            load();
          }}
          onCancel={() => setReplyingTo(null)}
        />
      )}
      {repliesTo(comment.id).length > 0 && <ol className="comment-thread is-replies">{repliesTo(comment.id).map(drawThread)}</ol>}
    </li>
  );

  return (
    <LabelRow rule="single" label={comments.length ? `Comments (${comments.length})` : "Comments"} className="comments-row">
      <div id="comments" className="comments">
        {comments.length > 0 && <ol className="comment-thread">{repliesTo(null).map(drawThread)}</ol>}
        <CommentForm entryId={entryId} onSent={load} />
      </div>
    </LabelRow>
  );
}
