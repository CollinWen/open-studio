/**
 * Calls to the backend's comment endpoints (backend/app/features/comments/routes.py),
 * for the owner: comments, newest first (one entry's thread oldest first),
 * narrowed by entry, assistant, run, kind, who it's addressed to or only open questions; writing one or a
 * reply; taking one down; how many questions wait on an answer. Pass the oldest comment's time as `before` for the next page.
 */

import type { Comment, CommentCreate } from "../types/comment";
import { backendRequest } from "./backendRequest";

export interface CommentFilters {
  entry?: string;
  assistant?: string;
  run?: string;
  kind?: string;
  /** Only questions nobody has answered. */
  open?: boolean;
  q?: string;
  /** Only comments addressed to this assistant (or "owner"): its inbox. */
  mentioning?: string;
  before?: string;
  /** At most this many (a page at most). */
  limit?: number;
}

export function fetchComments(filters: CommentFilters) {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(filters)) if (value) params.set(name, String(value));
  const query = params.toString();
  return backendRequest<Comment[]>(query ? `/api/comments?${query}` : "/api/comments");
}

export const addComment = (comment: CommentCreate) =>
  backendRequest<Comment>("/api/comments", { method: "POST", body: JSON.stringify(comment) });

/** How many questions wait on an answer, all of them (the studio's comments count). */
export const fetchWaitingCount = () =>
  backendRequest<{ count: number }>("/api/comments/waiting-count").then((reply) => reply.count);

export const deleteComment = (id: string) => backendRequest<void>(`/api/comments/${id}`, { method: "DELETE" });
