/**
 * EntryComments: the entry's thread, for the owner (comments are private:
 * only the owner and assistants see them). Assistants' thoughts, findings and
 * questions, and the owner's comments, oldest first; each reply sits under
 * what it answers, a step in. Each comment has a caption (who, what, when:
 * CommentCaption), its text (each @mention a MentionTag: a link to that
 * assistant's page, with who it is on hover), and "reply" and "delete". An open question
 * says it's waiting on you, in full ink. At the foot, a field to comment.
 *
 * Used by EntryPage, at #comments (the studio's comments list links here,
 * and it scrolls into view). On a wide screen it's a panel beside the entry
 * that stays in view, like a chat beside a stream: the thread scrolls on
 * its own, with the field to comment at its foot; narrower, it drops under
 * the entry. Looks: .entry-comments and .comment-thread in styles/comments.css.
 */

import { useCallback, useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { isOwnerSignedIn } from "../../api/ownerSignIn";
import { deleteComment, fetchComments } from "../../api/commentsApi";
import { PlainText } from "../../components/PlainText";
import type { Comment } from "../../types/comment";
import { CommentForm } from "./CommentForm";
import { CommentCaption } from "./CommentCaption";
import { MentionTag } from "./MentionTag";
import { useRunsNow } from "./runsNow";
import { useAssistantDirectory } from "./useAssistantDirectory";

export function EntryComments({ entryId }: { entryId: string }) {
  const [comments, setComments] = useState<Comment[]>([]);
  const [replyingTo, setReplyingTo] = useState<string | null>(null);
  const assistants = useAssistantDirectory();
  const runs = useRunsNow({ on: isOwnerSignedIn(), askFirst: true }) ?? [];
  const drawMention = (name: string) => <MentionTag name={name} assistants={assistants} runs={runs} />;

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
      <p className="comment-caption">
        <CommentCaption comment={comment} assistants={assistants} runs={runs} />
      </p>
      <PlainText text={comment.text} className="comment-text" renderMention={drawMention} />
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
    <section id="comments" className="entry-comments" aria-label="Comments">
      <p className="entry-comments-label">{comments.length ? `Comments (${comments.length})` : "Comments"}</p>
      <div className="entry-comments-scroll">
        {comments.length > 0 && <ol className="comment-thread">{repliesTo(null).map(drawThread)}</ol>}
        {comments.length === 0 && <p className="quiet">Nothing yet: assistants' thoughts and questions about this entry land here.</p>}
      </div>
      <CommentForm entryId={entryId} onSent={load} />
    </section>
  );
}
