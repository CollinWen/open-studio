/**
 * describeComment: the small caption over a comment, in a few plain words:
 * who wrote it ("you" for the owner, an assistant by name), what it is (a
 * thought, a finding, a question; a plain comment says nothing), and how
 * long ago, and whom it's addressed to: "scout · question · to @archivist ·
 * 3 h ago". An open question says it's waiting on you, unless it was
 * asked of another assistant.
 *
 * Used by CommentCaption (which makes the writer's name a link) and the studio's CommentList.
 */

import type { Comment } from "../../types/comment";
import { formatTimeAgo } from "./formatTimeAgo";

/** "you" for the owner, the assistant's name for an assistant. */
export function commentAuthor(author: string): string {
  return author === "owner" ? "you" : author.replace("assistant:", "");
}

export function describeComment(comment: Comment, now = Date.now()): string {
  return [commentAuthor(comment.author), describeCommentAfterAuthor(comment, now)].join(" · ");
}

/** The caption without who wrote it: "question · to @archivist · 3 h ago". */
export function describeCommentAfterAuthor(comment: Comment, now = Date.now()): string {
  const toOthers = comment.mentions.filter((name) => name !== "owner");
  const waiting = toOthers.length ? "question, waiting" : "question, waiting on you";
  const kind = comment.kind === "comment" ? [] : [comment.open ? waiting : comment.kind];
  const to = toOthers.length ? [`to ${toOthers.map((name) => `@${name}`).join(", ")}`] : [];
  return [...kind, ...to, formatTimeAgo(comment.created_at, now)].join(" · ");
}
