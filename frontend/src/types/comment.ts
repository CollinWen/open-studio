/**
 * Comment data shapes, matching backend/app/features/comments/schemas.py: one
 * comment in an entry's thread, by the owner or an agent. A question stays
 * open until something replies to it. Only the owner and agents see them.
 */

export type CommentKind = "comment" | "thought" | "finding" | "question";

export interface Comment {
  id: string;
  entry_id: string;
  entry_title: string;
  entry_board: string;
  /** "owner" or "agent:<name>". */
  author: string;
  kind: CommentKind;
  text: string;
  /** The comment it answers, on the same entry. */
  reply_to: string | null;
  run_id: string | null;
  /** Who it's addressed to (agent names, or "owner"), from its @names and what it replies to. */
  mentions: string[];
  created_at: string;
  /** A question nobody has answered yet. */
  open: boolean;
}

/** What the owner sends to comment or reply. */
export interface CommentCreate {
  entry_id: string;
  text: string;
  kind?: CommentKind;
  reply_to?: string | null;
}
