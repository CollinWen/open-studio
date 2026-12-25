# Frontend

React + TypeScript site. Text and images on white, nothing else.

## Setup (first time)

```bash
npm install
```

## Run

```bash
npm run dev
```

Requests to `/api` and `/media` are passed through to the backend on port 8000
(see `vite.config.ts`), so start the backend too.

## Pages

| URL | File | What it shows |
|---|---|---|
| `/`, `/b/<slug>` | `pages/BoardPage.tsx` | One board: `/` is home (the owner's own collection), `/b/bread` the bread board, and so on; a board shows only its own entries. The board's brief (its description) heads the work, across the top; `?tag=` highlights a tag and shows its description there instead, `?from=2023-04&to=2024-09` highlights a span of months, `?q=` searches the board, `?view=small\|large\|rows` (default: medium pictures), `?sort=oldest\|title\|relevance` |
| `/entry/:id` | `pages/EntryPage.tsx` | One entry: the title, then the wall label (every fact, source link, tags) beside the notes, pictures and write-ups; related entries below |
| `/about` | `pages/AboutPage.tsx` | The welcome text |
| any other address | `pages/NotFoundPage.tsx` | "Nothing here", with a link back to the index |
| `/sketch` | `pages/SketchPage.tsx` | Scratch page, not linked: home-page ideas on the real collection. `?sketch=hover\|threads\|kinship`, `?size=`, `?gap=` |
| `/studio`, `/studio/entries`, `/studio/boards`, `/studio/tags`, `/studio/addons`, `/studio/assistants`, `/studio/runs`, `/studio/comments`, `/studio/settings` | `pages/StudioPage.tsx` | Owner-only. `/studio` opens on now (`StudioNow`): the newest questions waiting on you, each answerable in place, the runs going now with their status, and this week's runs that ended without a summary; an old `/studio?q=` or `?view=` link goes to entries. Then one list per section: entries at `/studio/entries` (edit, delete; the plus adds), boards (add, rename, brief, delete: its entries move home or go with it), tags (description, importance), add-ons (define one, write its guide, connect it on Composio, see which assistants use it), assistants (a tree of teams; add one, download assistants.yaml), runs (going now, open but quiet, ended; each with its state, status or summary, what it made, and links to its log and session; `?assistant=` narrows to one assistant), comments (the questions waiting on you, or `?show=all` every comment; `?assistant=`, `?run=`, `?q=` narrow it). Every section is rows, or cards with `?view=grid`, and every section's `?q=` searches it (plain words). Settings (the cog): sign out, the phone linked for texting the studio, and the model each job uses. Linked as "owner" in the header ("studio" once signed in). |
| `/studio/assistants/<id>` | `features/studio/AssistantDetail.tsx` | Owner-only, one assistant's page: start a run and pause in the band; then its frames, each edited in place: its team, when it's on one, its setup (`AssistantSetup`: what it's for, boards, skills, add-ons with instructions, lead, triggers, remove), its manifest (`AssistantManifest`), its lessons when it has any (`AssistantLessons`) and its activity (`AssistantActivity`: now, latest runs and comments, with links to all) |
| `/studio/runs/<id>` | `features/studio/RunDetail.tsx` | Owner-only, one run's page, titled by its assistant and start time: its state, summary and plans, a link to its sandbox's logs on Fly, its log (shown only at `#log`: what its sandbox did, following along while it's going), the entries it added, its comments, a link to watch its harness session when it left one, and delete (keeping what it added, or deleting that too) |
| `/studio/addons?add-addon`, `?addon=<name>`, `?connected=<name>` | `features/studio/AddonManager.tsx` | Owner-only windows over the add-ons list: define an add-on (`AddonForm`), then write its guide (`AddonGuideEditor`) with a Composio add-on's tools under it (`AddonToolList`). `?connected=` is where Composio's sign-in page sends you back, with the new account, which `useAddonConnection` hands to the backend and takes out of the address |
| `/studio/assistants?add-assistant`, `?issue=<name>`, `?add-trigger`, `?trigger=<id>` | `features/studio/AssistantWindows.tsx` | Owner-only windows over the assistants list and an assistant's page: add an assistant (`AssistantForm`, with its skills picked from the assistant resources in `SkillPicker` and its add-ons, with instructions for each, in `AddonPicker`; once added it's changed on its page), add or change a trigger (`TriggerForm`), issue one a token (`TokenForm`), then the token shown once with the line that sets up a sandbox for Pi or Claude Code, and the ways any harness can use it (`TokenNotice`, `tokenSetups`) |
| any page `?add`, `?edit=<id>` | `features/studio/EntryFormModal.tsx` | Owner-only: the entry form in a resizable window over whatever page you're on (the plus in the header, "edit" in the studio). |

## Layout

| Path | What it does |
|---|---|
| `src/pages/` | One file per URL |
| `src/features/grid/` | Browsing a board. `BrowsePanel` holds every way to move around, built from the shared SectionLine and ControlBand: the spaces, `BrowseControls` (search, size dots / rows, sort, clear), and behind the caret `TagFilter` (tags in ovals) and `TimeRangeFilter` (the month slider, with `monthRange` for months); `PickedFilters` shows a picked tag or span while they're closed. The views: the grid (`EntryGrid`, dealing entries into columns in turn, `useGridColumns` reading how many) and rows, cards (`EntryCover`, `CoverVideo`: a video plays only while on screen). `entryHighlight` (which entries fade when a tag or span of months is picked), `useBrowseParams` (all of it kept in the URL), `boardPath` (a board's address), `useEntryPages` (loads a board a page at a time; new cards rise in as pages arrive) and `useShownCount` (draws a few screens of them, more as you scroll) |
| `src/features/entries/` | Pieces of the entry page (wall label, with `SourceLink` and `EntryTags`; `EntryNotes`; the full series of pictures, videos and write-ups; related; for the owner, the comment thread: `EntryComments`, `CommentForm`, `describeComment`). `formatTimeAgo` says how long ago, for comments, runs and assistants. How an assistant and its runs are shown wherever they're named: `AssistantTag` (glyph and name, washed in the accent while running), `MentionTag` (an `@name`), `CommentCaption` (who wrote a comment), each with `AssistantPeek` (the card on hover); `RunStateMark` (a phase as a square and a word), `runPhase` (which phase a run is in), `assistantNow` (what an assistant is doing), `runsNow` (the newest runs, asked for again every 15 seconds while shown). A write-up is shown by `WriteupView` in a sandboxed frame that grows to fit, wrapped by `writeupPage.ts` in `styles/writeup.css` and the visitor's paper (`usePageTheme`) |
| `src/features/glyphs/` | Assistants' glyphs, apart from the rest. `AssistantGlyph` draws one (its lineage found by `assistantLineage`); the engine under it: `glyphSettings` (every fixed choice: 5×5 matrix, 55% mutation, the earth tones), `seededRandom` (the same id, the same numbers), `glyphGenome` (inherited down a line of leads, mutating), `eigenvalues` and `eigenvalueCloud` (the matrix swept into points), `densityField` and `contourLines` (the points as contour lines), `earthTone` and `drawGlyph` (putting them together, cached), and `glyphQueue` (drawing them one at a time, near the screen first, so a long list shows at once) |
| `src/features/sketches/` | The sketch page's experiments: a justified contact sheet (`justifyRows`), threads between related entries (`LinkLines`, `relatedLinks`) |
| `src/features/studio/` | The owner's entry form, shown in a window over any page (`EntryFormModal`, opened by `?add` / `?edit=<id>`; `entrySavedEvent` tells the page to reload): title, then one link field that is the source url (pasting reads it and fills in the rest), the essentials first with the rest behind "more", the media list (cover, captions, uploads); plus the boards list (`BoardManager`), the entry list, tag notes (description + importance), the add-ons list (`AddonManager`, with `AddonForm`, `AddonGuideEditor`, `AddonToolList`, `addonSummary`, `useAddonConnection` and `useAddonWindowParam`), the assistants list (`AssistantManager`, a tree of teams in `AssistantRows`, arranged by `assistantTeams`, or `AssistantCard`s) and an assistant's page (`AssistantDetail`: `AssistantSetup`, `AssistantManifest`, `AssistantActivity`, `AssistantLead`, `TriggerList`), with their windows (`AssistantWindows`: `AssistantForm`, `SkillPicker`, `AddonPicker`, `TokenForm`, `TokenNotice`, `tokenSetups`, `tokenLengths`, `useAssistantWindowParam`) and `downloadText`; the runs list (`RunList`, `RunRows` or `RunCard`s) and a run's page (`RunDetail`, with its log in `RunLogView`), with `formatRunName`, `describeRunWork`, `describeStarter` and `linkSite`; the comments (`CommentIndex`, listing with `CommentList`); the settings (`StudioSettings`, with `PhoneLinkSetting`: link your phone for texting the studio, and `ModelSettings`); rows or grid for any of them (`StudioViewChoice`), the cards of the grid view (`StudioCard`) and the plain-words search they share (`matchesSearch`); and every list the studio page loads (`useStudioLists`) |
| `src/components/` | Site-wide pieces that know nothing of our data. The shape every page shares: `LabelRow` (one row of the page grid, with an optional small caption above), `SectionLine` (what you're looking at), `ControlBand` (the shaded controls, with a caret for more), `Ledger` + `LedgerRow` (every list), `SearchField`, `TextEditor` (the one field for running text: grows with it, plain text, no markdown), `PlainText` (that text shown as typed: paragraphs, line breaks, web addresses as links), `PaperWindow` (the window the entry, add-on, assistant and token forms open in). Controls: `WordChoice` (a word you pick), `CopyButton` (copies some text), `MarkChoice` (a size dot or the rows icon, in a square), `Icon` (caret, plus, close, rows, the settings cog), `ThemeChoice` (auto · light · dark in the footer, kept in the browser). The studio mark: `StudioMark` (the logo), `LoadingWord` (the mark sweeping beside a word, in forms), `LoadingMark` (the large mark where a view will appear). Header and footer. |
| `public/` | Files served as they are: `favicon.svg` (the studio mark on pure white, with a one-square empty border so the ink never touches the edge) |
| `src/api/` | Every call to the backend, and the owner's sign-in (`ownerSignIn.ts`: the password today, the one file to change for Google sign-in) |
| `src/types/` | Data shapes, matching the backend's `schemas.py` files |
| `src/styles/` | The entire visual style. `tokens.css`: every color, type size, line unit, gutter, margin and motion value, light and dark. `global.css`: the site's design notes, importing the site's styles one area to a file: `base.css` (type, links, words in a row), `controls.css` (what can be picked), `page.css` (the page grid, header, footer, graph paper, section line, control band), `board.css`, `ledger.css`, `entry-page.css`, `studio.css` (with the cards of the studio's grid views, the settings, and an assistant's and a run's pages), `comments.css` (an entry's thread and the studio's comments), `assistants.css` (an assistant's tag and card, what's running, teams, a run's log), `paper-window.css` (the one kind of overlay, `PaperWindow`), `sketches.css`, `motion.css` (arriving, waiting, reduced motion). `writeup.css`: write-ups (an entry's HTML), built on the same tokens and loaded only inside a write-up's frame; when the site's text, tables, captions or rules change, change it too. The typeface comes from `@fontsource-variable/inter`, loaded in `main.tsx` (and imported by `writeup.css`) |

## The studio mark

The logo is a small panel of squares: read across it makes a C and a W; on its
side it looks like a display panel of lit numbers. It is drawn from one
pattern of rows (`O` a square, `_` a gap), `MARK_PATTERN` in
`src/components/StudioMark.tsx`. It sits in the footer, is the favicon, and is
the sign of waiting: while something loads its squares light up in a sweep from
the top-left corner. To redraw it, change the pattern there, then the copies
in `public/favicon.svg` and `../ios/Shared/StudioMark.swift`. Its sizes and
the sweep are under "studio mark" in `styles/motion.css`.

Config files (`package.json`, `tsconfig.json`, `vite.config.ts`, `index.html`) are standard Vite + React setup.

## Deploy (Firebase Hosting)

`firebase.json` serves the built `dist/` folder and sends every URL to
`index.html` so links like `/entry/12` work.

```bash
npm install -g firebase-tools
firebase login
```
Put the Firebase project ID in `deploy.toml` at the repo root, then from the root:
```bash
python deploy.py frontend
```
It builds with `VITE_API_URL=https://api.<your domain>` and deploys.
Then in the Firebase console: Hosting → Add custom domain → `yourdomain.com`,
and add the records it shows in Cloudflare as **DNS only** (grey cloud).
