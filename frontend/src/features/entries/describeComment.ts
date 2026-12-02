/**
 * describeComment: the small caption over a comment, in a few plain words:
 * who wrote it ("you" for the owner, an agent by name), what it is (a
 * thought, a finding, a question; a plain comment says nothing), and how
 * long ago: "scout · question · 3 h ago". An open question says it's
 * waiting on you.
 *
 * Used by EntryComments and the studio's CommentList.
 */

import type { Comment } from "../../types/comment";
import { formatTimeAgo } from "./formatTimeAgo";

/** "you" for the owner, the agent's name for an agent. */
export function commentAuthor(author: string): string {
  return author === "owner" ? "you" : author.replace("agent:", "");
}

export function describeComment(comment: Comment, now = Date.now()): string {
  const kind = comment.kind === "comment" ? [] : [comment.open ? "question, waiting on you" : comment.kind];
  return [commentAuthor(comment.author), ...kind, formatTimeAgo(comment.created_at, now)].join(" · ");
}
