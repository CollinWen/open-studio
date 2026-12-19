/**
 * Data shapes shared across the frontend. These match the backend's
 * schemas.py files (entries, boards, tags); change both together.
 */

export type Visibility = "private" | "unlisted" | "public";

/**
 * One picture, video or write-up in an entry. The first item in an entry's list is its cover.
 * image: shown with <img>.  video: a video file.  embed: a player in an iframe (YouTube, Drive video).
 * html: a write-up (illustrated text the studio made safe), shown in the site's own style.
 * thumbnail_url: a still picture for the grid (needed for embeds; optional otherwise).
 */
export interface MediaItem {
  type: "image" | "video" | "embed" | "html";
  url: string;
  thumbnail_url: string;
  caption: string;
  /** An uploaded file's size; 0 when unknown (linked media, older uploads). */
  size_bytes: number;
}

export interface Entry {
  id: string;
  title: string;
  description: string;
  kind: string;
  source_name: string;
  source_url: string;
  media: MediaItem[];
  occurred_at: string;
  created_at: string;
  updated_at: string;
  visibility: Visibility;
  tags: string[];
  /** "owner", or "assistant:<name>" for an entry an assistant added. */
  added_by: string;
  /** Slug of the board it's on; "home" is the owner's own collection. */
  board: string;
  /** Pinned entries come first on their board. Only the owner pins. */
  pinned: boolean;
}

/** A separate space in the studio. "home" is the owner's own collection; its page is "/", the others' "/b/<slug>". */
export interface Board {
  slug: string;
  name: string;
  description: string;
  assistants: string[];
  /** How the board opens when the address picks nothing: a view (useBrowseParams' VIEWS) and a sort. */
  default_view: string;
  default_sort: string;
}

/** One page of entries from /api/entries/page. next_cursor is null on the last page. */
export interface EntryPage {
  entries: Entry[];
  next_cursor: string | null;
}

/** What the admin form sends. Empty tags means "suggest them for me". */
export type EntryDraft = Pick<
  Entry,
  "title" | "description" | "kind" | "source_name" | "source_url" | "media" | "visibility" | "tags" | "board" | "pinned"
> & { occurred_at: string | null };

/** A tag in use. importance: -1 hidden, 0 normal, 1 key (listed first, in black). */
export interface Tag {
  name: string;
  count: number;
  description: string;
  importance: TagImportance;
}

export type TagImportance = -1 | 0 | 1;

/** A prefilled draft read from a pasted link. Nothing is saved until the entry is saved. */
export interface CapturedLink {
  source_url: string;
  title: string;
  description: string;
  kind: string;
  source_name: string;
  occurred_at: string | null;
  media: MediaItem[];
}

/** For the owner only: what the studio read from one part of an entry (backend ReadingPart). */
export interface ReadingPart {
  part: "source" | "picture";
  address: string;
  text: string;
}

/** For the owner only: everything the studio read from an entry, and the text it embedded (backend EntryReading). */
export interface EntryReading {
  parts: ReadingPart[];
  embedding_text: string;
  has_embedding: boolean;
  embedding_model: string;
  embedding_is_current: boolean;
  waiting: boolean;
}
