/**
 * Calls to the backend's board endpoints (backend/app/features/boards/routes.py):
 * which boards exist (each a separate space with its own entries), and, for
 * the owner, making a board, changing its name, brief, assistants or how
 * it opens (its default view and sort), and deleting it.
 */

import type { Board } from "../types/entry";
import { backendRequest } from "./backendRequest";

export const fetchBoards = () => backendRequest<Board[]>("/api/boards");

/** Owner only. slug: lowercase letters, digits and dashes; the board lives at /b/<slug>. */
export const createBoard = (board: { slug: string; name: string; description: string }) =>
  backendRequest<Board>("/api/boards", { method: "POST", body: JSON.stringify(board) });

/** Owner only: change a board's name, brief, or the view and sort it opens on. */
export const updateBoard = (
  slug: string,
  changes: { name?: string; description?: string; default_view?: string; default_sort?: string },
) =>
  backendRequest<Board>(`/api/boards/${encodeURIComponent(slug)}`, {
    method: "PATCH",
    body: JSON.stringify(changes),
  });

/** Owner only: which assistants may add to a board. */
export const setBoardAssistants = (slug: string, assistants: string[]) =>
  backendRequest<Board>(`/api/boards/${encodeURIComponent(slug)}`, {
    method: "PATCH",
    body: JSON.stringify({ assistants }),
  });

/** Owner only: delete a board (never home). Its entries move home, or with `entries: "delete"` go with it. */
export const deleteBoard = (slug: string, entries: "home" | "delete") =>
  backendRequest<void>(`/api/boards/${encodeURIComponent(slug)}?entries=${entries}`, { method: "DELETE" });
