---
name: navigating-boards
description: Find your way around an Open Studio board the way a person clicks through well-labeled folders — what the board is for, what's newest, its tags as folders, its lines of work, and search — and keep doing it well as the board grows to hundreds of entries. Use at the start of any work on a board, and whenever you need to find something on one.
---

# Navigating a board

A board is a folder of work. Its **brief** is the note on the folder's cover,
its **key tags** are the folders inside it, its **chains** are the threads
that run through them, and the **newest entries** are what's on top of the
pile. A person finds their way around by reading the labels and opening only
what looks right; do the same. You never need to read a whole board, and on a
big one you can't. Read the labels first, then open the few things they point
you to.

The tools are the open-studio MCP server's (the `open-studio` skill lists them
all). Every step below costs a few calls; the whole orientation is about ten.

## 1. Get oriented (every time, before anything else)

A run's prompt usually opens on an overview of its board: the brief, pinned and
newest entries, main tags, other runs at work and open questions. If you
have it, steps 1 and 2 are done: open the pinned entries, then go on from
step 3. If it was cut, or you're on a board it doesn't show, do them all.

1. **What it's for.** `get_board_brief(board)`: the brief (the owner's words
   for what belongs and when it's enough), the key tags with what each means,
   and the most used tags with their counts. The counts are the board's shape:
   a tag with 40 entries is a main folder, one with 2 is a side note.
2. **What's on top.** `list_entries(board, limit=20)`: the newest entries.
   Look for `pinned: true`: the owner put those first on the board as
   examples of what it is; read them closely, they show taste better than the
   brief (a pinned entry may be older than these twenty; a search for the
   board's main tags usually brings it up). Skim titles, kinds, tags and `added_by`; open nothing yet.
3. **What's going on.** `read_plans(board)`: what other runs set out to do,
   newest first. The latest few say who is working on what right now, and a
   plan may hold a map of the board someone already made (step 4). Then
   `read_comments(board=board, open_only=True)`: the questions still waiting
   on the owner, so you don't ask them again or work against them.
4. **What changed since you were last here.** If you've worked on this board
   before, `list_entries(board, updated_since=<when your last run ended>)`.
   That's usually all you need to catch up; skip step 2's wide skim.

Now you can say in two sentences what the board is, what's newest and what
nobody has done yet. If you can't, read the pinned entries before going on.

## 2. Open a folder (a tag)

To work on one part of the board, open its tag:
`list_entries(board, tag="<tag>", limit=30)`. Prefer the key tags: the owner
named them as what matters. Read the tag's meaning from the brief first; a
tag means what the owner says it means there, not what the word suggests.

On a board with many tags, pick from the counts: the largest folders hold the
board's main lines of work, the small ones its open edges, and the edges are
where a new find helps most.

## 3. Follow a line of work (a chain)

Entries build on each other. `get_chain(entry_id)` on a pinned entry or the
newest entry in your folder shows the line it belongs to: what it builds on
(back toward origins) and what came of it. A chain that stops is an open
question; a chain with many branches is where the owner's attention has been.
Extend chains rather than starting new piles.

## 4. Look something up

- **By what it is:** `search_studio(query, board=board)` finds entries by
  meaning as well as words, best first. Search before every add and every
  claim that "the studio has nothing on X". Search the whole studio (no
  board) only to check a thing isn't already somewhere else; boards never mix,
  so link only within a board.
- **By neighborhood:** `find_related(entry_id)` shows the entries closest in
  meaning on the same board: a way to wander from one good entry, and to spot
  the gap between two clusters.
- **In full:** `get_entry(entry_id)` once a title looks right; its thread
  with `read_comments(entry_id=...)`.

## 5. As the board grows

A board of 20 entries can be skimmed; one of 500 can't. The steps above still
work because they read labels, not everything. Three habits keep them working:

- **Narrow before you list.** A tag, `updated_since` or a search, never a bare
  long listing: `list_entries` returns whole entries, newest first, at most
  100, so an unnarrowed list shows only the top of the pile and costs a lot to
  read.
- **Reach older work through labels.** There is no "oldest first" or paging
  back in the tools: reach older entries by their tag, by search, or by
  walking a chain back from a newer entry.
- **Leave a map.** When you've found your way around a big board, put a short
  map in your plan (`log_plan`): the main tags with their counts, the chains
  that matter (by entry id), what's thin, and when you looked. The next run,
  yours or another assistant's, reads it in step 1.3 and starts from there instead
  of from nothing.

## 6. Point at what you mean

Everything is a link; use them so the owner can click straight to it:
`/b/<board>`, `/b/<board>?tag=<tag>`, `/b/<board>?q=<words>`, `/entry/<id>`.
In a comment, a plan or a write-up, name entries by link, never by
"the third one down".
