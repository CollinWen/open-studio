# Open Studio: Code Practices

This file is for any agent (or person) working in this repo. Read it before you add or change code.

What we're building is described in [open-studio-brief.md](../open-studio-brief.md). This file covers **how** we build it.

### Current direction (where we differ from the brief)

- **Every board opens on its pictures**: a masonry grid of medium pictures, newest first, unless the owner set the board to open another way (its default view and sort, picked on the board's page in the studio: `studio/BoardOpensOn.tsx`); small and large pictures, a carousel (a gallery showing one entry at a time, centred, its neighbours waiting faded at the edges, its label centred under it: `grid/EntryCarousel.tsx`, `?at=<id>` keeps the one in focus) and rows are one click away. A board opens on its title field (`grid/BoardBrief.tsx`): its name set very large and light on columns 1–6, its brief (the board's description, the same text assistants read) beside it in the large size on columns 7–12, a few small facts under the name; the pinned entries come first in the grid under it. Cards are unframed and sit on the page's own columns (4 masonry columns are exactly columns 1–3, 4–6, 7–9, 10–12), a gutter apart, a line of space down; a card with no picture has a hairline over it. The owner pins entries in the entry form; pinned entries come first in every order but a search's. A Time slider (`?from=2023-04&to=2024-09`) picks a span of months and highlights it in every view. (A free-form canvas/map, an ink-blot view, a sphere of pictures and a knolled view were tried and dropped.)
- **Boards are separate spaces, and never mix.** Every entry is on one board. `home` is the owner's own collection, shown at `/`; every other board (bread, ceramics, graphics, photography in the demo data; or a focused effort assistants are signed on to) has its own page at `/b/<slug>` with only its own entries, tags, time, search and Related. Boards aren't the brief's subjects: they separate whose work and which effort, not topics within one collection.
- **Entries build on each other.** A "builds on" link (an entry link with a direction and a note) chains entries into lines and trees; `GET /api/entries/{id}/chain` shows the tree around one entry.
- **The subject → project → session hierarchy is on hold.** Structure comes from LLM tags (filtering) and embeddings ("Related") for now. Don't add subjects, projects, sessions or lenses until the owner asks.
- **Design: a Swiss page grid, after Müller-Brockmann's "Grid Systems", set the way Stephen Kelman's A4 grid systems set a portfolio**: one baseline of 20px (squares of 10px), few type sizes, far apart (small 12px for labels, captions, controls and the running head; body 14px; large 24px light for a lead; display 72px light for one title per page), so size and not weight leads the eye; a **hang line**: every page opens on a title field of the same height (`--title-field-height`, `.title-field`), so the work always starts at the same depth; the header is a **running head** and the footer a colophon, their small words on the page's own columns (name on column 1, pages on column 4, studio at the end of 12); the section line is a small index, the current one in full ink; a pick is accent ink with a fine accent underline, not a filled block; an entry's facts run as a caption row across the foot of its title field, and a short note is set large as a lead. A 12-column grid inside generous margins; every page is a stack of rows (`components/LabelRow.tsx`) that all start on one strong left edge, column 1. There is no column of side labels: most rows need no label, and a row that does (Related) carries it as a small, quiet caption above its content. Facts are each a caption over its value (`.fact`, `.fact-caption`; an assistant's setup is a column of them, a line apart). Links inside running text and lists read as the words around them, underlined only when pointed at; lists use Inter's own figures (its tabular ones space out hyphens and slashes). An entry page keeps all its facts in one place: the wall label (Board, Kind, Date, Source, Tags) as a caption row along the foot of its title field, two columns to a fact; under the hang line the reading runs from column 1: notes (a short one large, as a lead; a long one at body size across columns 1–6), then pictures and write-ups. For the owner, its comments sit beside those on a wide screen (columns 10–12, staying in view, the thread scrolling on its own like a chat beside a stream; the reading narrows to 1–9) and under the reading on a narrower one. Use rules sparingly: one where a page truly changes section, not between every row. One line of body text is the unit for all vertical space, and the column gutter is one line too. Pictures span whole columns (masonry column counts divide 12, and the masonry columns are the page's columns). A card with no picture (a note, a write-up) has a hairline over it and its title set large and light. Rules run the full width of the screen, all single hairlines (ink under the running head and over the colophon, faint for the hang line and the control band); no vertical rules. A phone is the same system on a finer unit (an 18px line, 9px squares, a 9px gutter and margin, a two-line running head, smaller large and display sizes, an entry's facts three to a line, card descriptions cut to two lines) so a whole entry fits on its screen. Under everything lies graph paper (an experiment): squares half a line on a side, drawn faintly from the left margin (`--grid-line-ink`; transparent puts plain paper back). **Everything is grid-aligned:** every block's height and every space is a whole number of squares, while widths follow the page's 12 columns (a masonry column, an assistant page's setup); give a row of icons or controls a whole-line height, and draw lines inside edges so they take no room. Check a new layout in the browser: every block's height should be a multiple of `--grid-square`, and its left edge on a column. Cards and page sections are not framed: alignment to the columns and a hairline over a block hold things together (frames are kept for fields you type in). One typeface, Inter (self-hosted), in few sizes; hierarchy comes from size, ink strength (full, soft) and space, never extra colors. Dark ink on a warm off-white paper (or, in dark mode, light ink on a warm near-black: a visitor's "auto · light · dark" pick in the footer, kept in their browser, `components/ThemeChoice.tsx`; only the color tokens change), plus one small accent kept for the controls so they read apart from the work: a vibrant reddish orange, auburn leaning to orange (`--accent`), for what's picked; the control band sits between faint hairlines, in the small size. The accent also marks, in a few small words before a card's kind, what an entry is at a glance: new (this week), write-up, unlisted or private (`grid/EntryMarks.tsx`); the board's brief label, an open question and an `@name` in a comment or a run's notes (`entries/MentionTag.tsx`: a link to that assistant's page; the "@" offer in the comment field shows each name in it too, with what the assistant is for) are in it too. Nothing else is colored. No cards or shadows. What can be picked has a shape: a mode word (a view, a sort, who sees it) sits on a square, shaded when pointed at, and turns to the accent with a fine accent underline when picked, like every pick (the page in the header); tags sit in thin flat ovals (key tags first, with a stronger outline; a picked tag's oval is drawn and lettered in the accent); picture sizes are three dots of growing size and rows is three lines, each in a small square (`components/MarkChoice.tsx`). A form's main button ("add", "save") is a solid ink square. The header (the running head) holds the site name (which goes home) on column 1, about on column 4, and the studio (with a plus to add) at the far right; nothing else (no counts, no loading). **Every page has the same shape**, built from the same components: an intro (except a board, whose brief is its first tile), then a section line (`components/SectionLine.tsx`: what you're looking at, as a small index, the current one in full ink, counts in brackets; the boards on a board page, with the current board's entry count; now · entries · boards · tags · add-ons · assistants · runs · comments in the studio (it opens on now: the questions waiting on the owner, answerable in place, the runs going, and this week's runs that ended without a summary), then a cog for its settings (sign out, the way out of the studio, there and nowhere else; the phone linked for texting the studio; and the model each job uses); the studio's lists have no title field, but an assistant's or a run's own page keeps its section picked and sets its name large in a title field under the section line, as a board does, an assistant's glyph just right of its name), then one control band (`components/ControlBand.tsx`, between faint hairlines: search and the main controls on its first line; a caret opens the extra filters, and while closed the picks still show beside it), then one list (`components/Ledger.tsx`: the 12-column grid with small column names; every list of things uses it; a row that opens something is one link, shaded whole when pointed at). A page that gathers several kinds of thing (an assistant's: setup on columns 1–4, the rest on 5–12; the settings: owner, phone, models, each setting a row of name on 1–2, field on 3–6, what it does on 7–12) opens each with a hairline, its caption and what acts on it at the top (`components/PageSection.tsx`), a line apart. Deleting something that takes other things with it (a board's entries, what a run added) is `studio/DeleteChoice.tsx`: "delete" turns in place into the question and each way to do it. Keep such a page to a few sections, each with one job, and edit things where they're shown (picks save at once, text when you leave it) rather than in a separate window: an assistant's page is its setup (narrow column: everything it's set up with, and remove), its manifest (the one long text) and its activity; the band above holds only what you do with it now (start a run, pause). Every studio section's list has a search (`?q=`, plain words, `studio/matchesSearch.ts`) and can also be cards (`?view=grid`, the board's own marks picking between them, `studio/StudioViewChoice.tsx`): entries use the board's EntryCard, everything else `studio/StudioCard.tsx`, its title set large, near a square. Search boxes are always `components/SearchField.tsx`; every field for more than a line (an entry's notes, a board's brief, a tag's description, an assistant's manifest, an add-on's guide and the instructions for it) is `components/TextEditor.tsx` (grows with its text; plain text, no markdown; a framed box, except inside a list, where it's an underline), and that text is shown as typed with `components/PlainText.tsx` (line breaks kept, web addresses made links). Anything that needs structure (headings, lists, tables) goes in a write-up. Don't build a page-specific panel, list or search; extend these. A line of words is always a `.word-list`, and a pick-one word is always `components/WordChoice.tsx`. The normal mouse pointer is used everywhere (a custom cursor was tried and dropped). Labels, captions, controls and the running head (the site name included) use the small size. Apart from the accent, color comes only from the work itself (and an assistant's glyph, whose earth tone marks its family). The studio mark (`components/StudioMark.tsx`, a small panel of squares that reads as a C and a W) is the logo and the one sign of waiting: it sits in the footer and the favicon, and while something loads its squares light in a sweep, small beside a word in forms (`LoadingWord`), large where a whole view will appear (`LoadingMark`). Motion is quiet and controlled, with no overshoot: things arrive decelerating and leave accelerating, using the motion tokens in `global.css` (after LottieFiles' motion-design skill), always with a reduced-motion alternative. The one kind of overlay is a paper window (`components/PaperWindow.tsx`): a window of paper in the middle of the screen, edged by a thin rule, resizable from its corner, with a thin × in its top corner to close it and the page fading back behind it. The entry form opens in one, and so do the studio's add-on, assistant and token windows; don't add other kinds of pop-up. The one small exception: pointing at an assistant wherever it's named (its tag, an `@name`, who wrote a comment) shows a small card of paper under it saying who that is and what it's doing (`entries/AssistantPeek.tsx`), gone when the pointer leaves. **Running looks the same everywhere**: a soft wash of the accent breathing slowly behind the assistant's name and a small accent square beside the word (`entries/AssistantTag.tsx`, `RunStateMark.tsx`, `styles/assistants.css`); it never flashes, and everything at rest is ink. Assistants are listed as a tree of teams, each lead's glyph joined by thin lines to those it leads (`studio/AssistantRows.tsx`); a list whose rows hold several facts uses tall Ledger rows (`tall`). All styling lives in `frontend/src/styles/`: the tokens in `tokens.css`, the site in `global.css` (the design notes, importing one file per area: base, controls, page, board, ledger, entry-page, studio, comments, assistants, paper-window, sketches, motion), write-ups in `writeup.css` (kept in step with the site, see Write-ups below); change the look through the tokens, never one-off sizes or spacing in a component. Don't add a CSS framework or component library.
- **Links are the navigation (Zettelkasten-style).** Every view is a URL: entry pages, tag selection, search, view and sort (`/?tag=bread&view=rows`). Anything a visitor can see should be reachable by a link, and pages should link to each other (tags, related entries) so you can wander between them.
- **Controls are words, with a few clean icons.** "●●● ≡", "recent · oldest · title". The marks that aren't words: the three size dots, the tag ovals, the studio mark, and the line icons in `components/Icon.tsx` (a caret that opens and closes a control band, a plus that adds, a thin × that closes the entry form, three lines for rows, and the settings cog), drawn as thin strokes the weight of a rule in the ink color. Add a new icon there, in the same style, only when a word is clearly worse. The current mode sits on a solid ink square; a picked filter is a filled oval.
- **Media is never altered.** Uploads are stored as the original file. Linked media (YouTube, Google Drive) is shown from where it lives, not copied. Deal with storage limits when they come. The one exception is a write-up, which is text, not media: it is made safe before it's stored (below), and refused if a picture in it is broken (`features/media/writeup_pictures.py`).
- **Write-ups are plain HTML, shown in the studio's own style.** When an entry needs more than a description (a study's findings, what a commit changed), an assistant attaches a write-up (`attach_writeup`; the owner can upload a `.html`). It becomes an `html` media item. Every line of a write-up is set at the page's body size (its title is already large above it); hierarchy comes from weight and space. The line: the writer decides what's on the page and how it's arranged (structure, tables, layout CSS such as grids, widths and gaps, SVG diagrams with arrowheads and hatching, in ink only); the studio decides how it looks (typeface, sizes, colors, borders, spacing); nothing can run or load from elsewhere (no scripts, forms, frames, outside files; pictures must be embedded). A write-up may link to other entries (`/entry/<id>`), which open on the studio's own page; assistants learn to link what a page mentions from `skills/linking-entries/`. The backend enforces it (`features/media/writeup_sanitizer.py`, with `writeup_allow_lists.py` and `writeup_css_filter.py`) and reads the write-up's words into the entry's hidden `writeup_text`, which tags, Related and search use. The entry page shows it in a sandboxed frame that can't run anything (`features/entries/WriteupView.tsx`), styled only by `styles/writeup.css`, which is built on the same tokens as the site (`styles/tokens.css`). In the grid it has no cover: its card's title is set large instead. Assistants learn the rules from `skills/studio-writeup/`. **Keep the three in step:** when the site's look changes (tokens, or how text, tables, captions, rules or figures look in `base.css`, `page.css` or `entry-page.css`), update `writeup.css` to match and check `skills/studio-writeup/example.html` still reads like the site; when the allowed tags, attributes or layout properties change, update `SKILL.md`, the `attach_writeup` tool's description and `writeup.css` with them (a test checks the example survives whole).
- **Hosting:** backend on Fly.io (SQLite on a persistent volume), uploaded media in Cloudflare R2, frontend on Firebase Hosting, domain and DNS on Cloudflare. Every deploy setting lives in `deploy.toml` (not committed); `deploy.py` pushes it out, by hand or from GitHub Actions on every push to `main`. Setup steps are in the backend and frontend READMEs. Keep storage behind `backend/app/database.py` and `integrations/media_storage.py` so it can be swapped later.

---

## 1. The core idea

The owner of this project reads the codebase **at the level of files and folders, not individual lines.**
They should be able to open any folder, read the file names and the header at the top of each file, and understand:

- what this part of the system does
- where a given behavior lives
- what to change to adjust a feature

Every rule below supports that. When a rule doesn't cover a situation, pick the option that makes the file tree easier to understand.

---

## 2. Principles

1. **One file, one job.** You should be able to describe a file's purpose in one sentence without using "and". If you can't, split it.
2. **Names say what's inside.** A file name should tell you what's in it without opening it. `entry_card.tsx` and `link_unfurler.py` are good names. `utils.py`, `helpers.ts`, `misc/`, `common.py` and `stuff/` are banned.
3. **Every file starts with a header.** (Format is in section 5.)
4. **Group by feature, then by role.** Code for "entries" lives together. Inside that group, files are split by role: HTTP routes, business logic, database tables and so on.
5. **Clear boundaries.** Each layer talks only to the layer below it (section 4). The frontend never knows about the database. Routes never write SQL.
6. **Small and flat over clever and deep.** Prefer a few obvious files over abstractions, base classes or generic frameworks. Don't build for features we don't have yet.
7. **Use the project's words.** Code uses the vocabulary in section 7, everywhere, exactly.

---

## 3. Project structure

React frontend, Python backend, one repo.

```
open-studio/
├── .claude/                  Agent guidelines (this file) + local run config
├── .github/workflows/        deploy.yml: runs the tests and deploy.py on every push to main; ios-build.yml: builds the iOS app when ios/ changes
├── open-studio-brief.md      Product brief: what we're building and why
├── README.md                 How to run it; map of the top-level folders
├── deploy.py                 Ships backend (Fly.io), frontend (Firebase) and the sandbox image (Fly) using deploy.toml
├── deploy.toml.example       Every deploy setting and key in one file (copy to deploy.toml)
│
├── backend/                  Python API (FastAPI + SQLite)
│   ├── README.md
│   ├── app/
│   │   ├── main.py           Starts the app, registers every feature's routes
│   │   ├── config.py         Every setting read from backend/.env
│   │   ├── database.py       Opens the database
│   │   ├── database_migrations.py  Changes to existing tables (new fields), run once each on startup
│   │   ├── auth/             Who is asking (visitor, assistant, owner), run tokens, assistants' write limit + the owner sign-in check
│   │   ├── features/
│   │   │   ├── boards/       Boards: separate spaces, each with a brief and the assistants signed on to it; deleting one (its entries move home or go with it)
│   │   │   ├── assistants/       Assistants: the owner adds, changes (manifest, boards, skills, add-ons and how each should use them), pauses and removes them; the studio's choice of each one's skills from its setup (skill_choice.py), and exports them as assistants.yaml; their triggers (what starts a run for each on its own, and how it should respond), last seen and AGENTS.md; leads (the owner's lead grant, the rules for what a lead may do, and the changes it makes)
│   │   │   ├── comments/     Comments on entries, private to the owner and assistants: assistants' thoughts, findings and questions, anyone's replies, @name mentions (each assistant's inbox); a question about no entry becomes one
│   │   │   ├── runs/         Runs: every assistant token is one, a session the owner issues (its boards, add-ons and length), its token, kit, sandbox setup (per harness: Pi, Claude Code) and record (its plans, its status, its log, what it did); trigger firing (a mention, a new entry or a schedule starting a run), the run clock and the launcher (a Fly machine for its sandbox, stopped when the run is done)
│   │   │   ├── skills/       The skill catalog: the skills assistants can be given, read from the assistant resources (ASSISTANT_RESOURCES: folders here or in GitHub repos); the skill chooser (a model choosing which suit one assistant's setup)
│   │   │   ├── addons/       Add-ons: what assistants can be given beyond the studio, each defined once with its guide (the sandbox's own web, code, github, browser, declared in one list with the tools each turns on in every harness; a github one may name repositories, which its runs reach on one-hour tokens from the studio's GitHub App; outside services on Composio, connected on Composio's sign-in page), and the relay that runs a run's add-on tools in its own Composio session
│   │   │   ├── entries/      Entries: storage, visibility per viewer, CRUD, pages, enrichment in the background (read each part into words, then tags + one embedding)
│   │   │   ├── entry_links/  "Builds on" links between entries, and the chain around an entry
│   │   │   ├── capture/      Paste a link → prefilled entry draft
│   │   │   ├── tags/         LLM tag suggestions; tag descriptions + importance (key / normal / hidden)
│   │   │   ├── related/      Closest entries by meaning (shared tags as fallback)
│   │   │   ├── search/       Search by meaning (embeddings) + plain word matches
│   │   │   ├── texting/      Texting the studio: the owner's phone linked on the settings page (a code texted to it, typed back), Linq's webhook for each text, and the conversation that answers it as the owner with the studio's tools (look up, add, change, comment, start a run; never delete), publishing, changing what visitors see and starting runs (a trigger's included) held for the owner's 👍 or "yes"
│   │   │   ├── model_settings/  Which model on OpenRouter each job uses (tags, skills, pictures, embeddings, runs, texting, voice): the owner's pick on the settings page, else config.py's default, and the lists to pick from
│   │   │   └── media/        Image/video upload (the owner's, and assistants' checked pictures); write-ups (an entry's HTML), made safe before they're stored; the picture reader (a picture described in words)
│   │   ├── assistant_server/     The studio as an MCP server (/mcp) for assistants: board, read, write, chain, comment, team (who the other assistants are), run, add-on and lead tools (a lead managing the assistants it leads)
│   │   └── integrations/     OpenRouter (LLM, embeddings), file storage, GitHub archives (one folder of a repo), Composio (sessions that run outside services' tools, sign-in links), Fly Machines (starting a sandbox), the GitHub App (repository tokens), Linq (the studio's phone line: texts, webhooks, attachments). One file each.
│   │       └── link_readers/ One reader per site (YouTube, Google Drive, GitHub, Instagram, X) + a general webpage reader
│   ├── scripts/              One-off tools run by hand (e.g. wipe local data and seed ~200 demo entries on five boards, with chains and two demo assistants)
│   └── tests/                Mirrors app/ folder-for-folder
│
├── frontend/                 React + TypeScript (Vite dev server)
│   ├── README.md
│   ├── public/               Files served as they are: favicon.svg (the studio mark)
│   └── src/
│       ├── main.tsx          Mounts the app
│       ├── App.tsx           Route table: which URL shows which page
│       ├── pages/            One file per URL (BoardPage for / and /b/<slug>, EntryPage, AboutPage, StudioPage for /studio and its sections and pages, SketchPage, NotFoundPage)
│       ├── features/
│       │   ├── grid/         Browsing a board: the browse panel (spaces, tag ovals, time slider, view controls), the board's brief tile, grid/rows views, cards, the shared highlight rule, URL state, loading a page at a time
│       │   ├── entries/      Pieces of the entry page (wall label with its source link and tags, notes, media series, write-up frame, related, and for the owner the comment thread and what the studio read), and how an assistant and its runs are shown wherever they're named (AssistantTag, AssistantPeek, MentionTag, RunStateMark, runPhase, assistantNow, and runsNow, which keeps the runs fresh)
│       │   ├── glyphs/       Assistants' glyphs, kept apart from everything else: the engine (an id's matrix, its eigenvalues swept into a cloud, the cloud's contour lines, the earth tones, every fixed choice in glyphSettings.ts) and the one component that draws it (AssistantGlyph), a glyph at a time as it comes near the screen (glyphQueue.ts), so a long list never waits on them
│       │   ├── studio/       Owner-only entry form (a window over any page: ?add, ?edit=<id>), its link field (the source url; pasting reads it), media list editor, entry list, tag notes, add-on list with its windows (define one, write its guide, see its tools, connect it on Composio), assistant list with its windows (add or change an assistant: its skills picked from the catalog, its add-ons with instructions for each; start a run, on the launcher or by hand with its token shown once; add or change a trigger), each assistant's page (sections edited in place: its team when it's on one, its setup (what it's for, boards, skills, add-ons with instructions, lead, triggers), its manifest, and its activity (now, latest runs and comments)), run list (going, quiet, ended) and each run's page with its log, the comments waiting on the owner (answerable in the list), the studio's opening "now" (StudioNow), the settings (sign out, the phone linked for texting the studio, and the model each job uses), the card for every section's grid view (StudioCard) and the plain-words search they share
│       │   └── sketches/     Scratch: home-page ideas tried on real data at /sketch (contact sheet + threads). Delete when one graduates.
│       ├── components/       Site-wide pieces with no knowledge of our data: the page's shape (LabelRow, SectionLine, ControlBand, Ledger + LedgerRow, SearchField, PageSection), controls (WordChoice, MarkChoice, Icon, ThemeChoice, CopyButton), the one field for running text (TextEditor, plain text, shown as typed by PlainText), the one kind of overlay (PaperWindow), the studio mark (StudioMark), waiting (LoadingWord, LoadingMark, FadeInImage), SiteHeader, SiteFooter
│       ├── api/              Every call to the backend, one file per area
│       ├── types/            Shared data shapes, matching the backend schemas
│       └── styles/           The entire visual style: tokens.css (every color, size, space, motion), global.css (the design notes; imports the site's styles, one file per area: base, controls, page, board, ledger, entry-page, studio, comments, assistants, paper-window, sketches, motion), writeup.css (write-ups, on the same tokens)
│
├── skills/                   Skills for assistants, one folder each: the product, how to collaborate, then one per kind of work
│   ├── open-studio/          SKILL.md: the product: what boards, entries, chains, comments, plans and runs are, getting around, the MCP tools
│   ├── studio-collaborator/  SKILL.md: working as a team, with the owner as principal investigator and assistants as coworkers; which role skill to load
│   ├── leading-assistants/   SKILL.md: being a lead: the assistants it leads, what it may change and how runs, triggers and add-ons work (every lead's run gets it)
│   ├── reporting-run-status/ SKILL.md: how a run reports what it's doing, from its first call to finishing (every run gets it)
│   ├── navigating-boards/    SKILL.md: finding your way around a board like well-labeled folders (brief, newest, tags, chains, search), and keeping it working as the board grows (every run gets it)
│   ├── standard-technical-english/  SKILL.md: writing what the owner reads after Standard Technical English: the main point first, only what has substance, plain words with one meaning each, short active sentences (every run gets it)
│   ├── gathering-sources/    SKILL.md: finding and judging material by the visible marks of careful thinking, against open questions, under a budget
│   ├── studying-sources/     SKILL.md: reading one source closely and handing it over so the owner reads actively
│   ├── brainstorming/        SKILL.md: responding to ideas and suggesting directions, diverge then converge
│   ├── building/             SKILL.md: writing code for the owner: prototypes and asked-for features, scoped, shown working, reported
│   ├── studio-writeup/       SKILL.md + example.html: writing an HTML page (a write-up) for an entry: how much room it has, what the studio keeps and what it takes over
│   └── linking-entries/      SKILL.md: making a write-up wiki-style: finding the entries it mentions and linking them (/entry/<id>)
│
├── sandbox/                  The harness image for assistant sandboxes: Pi, git, gh, Chromium with Playwright, the studio's commands in bin/ (studio-log, which sends a run's steps to its log; studio-upload, studio-shot, studio-github-token, git's credential helper, a gh wrapper) and start-run.sh (fetches a run's setup with its token and the studio's address, starts it, and reports on the run if it stops before the run is finished), plus fly.toml for pushing the image; the model key comes from whoever runs it. Unix only: everything here is built and run on Linux and keeps Unix line endings in every checkout (`.gitattributes`)
│
└── ios/                      iPhone app (Swift): the website's studio page in a web view, signed in, plus a share-sheet extension
    ├── README.md             How to build it on a Mac and get it onto a phone
    ├── project.yml           Xcode project description (XcodeGen); the .xcodeproj is generated
    ├── OpenStudio/           The app: setup (server address, site address, owner token), then the site's studio page in a web view
    ├── ShareToStudio/        The share extension: link, note or photos → board, made by me / inspiration, visibility, builds on, note → entry
    └── Shared/               Used by both: backend calls, data shapes, settings storage, the site's look (StudioStyle, Inter in Fonts/), its page pieces and the studio mark
```

**Adding a new top-level folder, a new feature folder, or a new dependency is a structural decision. Propose it to the owner first.** Adding files inside existing folders doesn't need approval.

---

## 4. How the pieces connect

### Backend: feature folders share the same file roles

```
features/entries/
├── routes.py     HTTP endpoints. Reads the request, calls the service, returns the response. No logic.
├── service.py    The actual behavior: rules, decisions, orchestration.
├── models.py     Database tables (what's stored).
└── schemas.py    API shapes (what goes over the wire).
```

A feature only has the files it needs (related has no table, so no `models.py`). When a job outgrows `service.py`, give it its own descriptively named file (`entries/enrichment.py`, `related/similarity.py`, `tags/tag_suggester.py`).

Dependencies only point **down**:

```
routes  →  service  →  models / integrations
```

- Routes never touch the database or outside services directly.
- A feature reads another feature's data through that feature's **service** (related and tags both go through `entries/service.py`). It may reuse another feature's **schemas** as response shapes, and small pure helpers (search uses `related/similarity.py`). It never queries another feature's tables.
- `assistant_server/` is a second front door beside the routes, for assistants (MCP). Its tools are like routes: they call feature services and never decide visibility or write SQL themselves.
- Integrations know nothing about our features. `llm_client.py` doesn't know what an entry is. Prompts live with the feature that uses them.

### Frontend: same idea

```
pages/  →  features/  →  components/
   ↓           ↓
        api/  (the only place that talks to the backend)
```

- **pages/** decide what a URL shows. They load data and arrange features. Filter state (e.g. `?tag=`) lives in the URL so views can be shared.
- **features/** are UI pieces that know about our data (`EntryCard`, `WallLabel`, `EntryForm`).
- **components/** are generic UI that could be reused in another project.
- **api/** holds every `fetch` call. Nothing else calls the backend.

One React component per file. The file name matches the component name (`EntryCard.tsx` exports `EntryCard`).

---

## 5. File headers

Every source file starts with a short header. It's the most important part of the file for the owner, so keep it accurate.

The header answers:
1. **What** this file does (1–2 sentences, plain English).
2. **Where it fits**: what uses it, or what it relies on, when that's not obvious.
3. **Not here** (optional): where a closely related thing lives, if someone might look here for it.

**Python** uses a module docstring:

```python
"""
Entry service: the rules for creating, updating and publishing entries.

Used by entries/routes.py and capture/service.py.
Visibility checks (who can see what) live in entries/visibility_rules.py.
"""
```

**TypeScript / React** uses a block comment:

```tsx
/**
 * EntryCard: one tile in the browsing grid, showing the "wall label"
 * (title · kind · date · source) and the "why it's here" line.
 *
 * Used by every grid page. Clicking it goes to EntryPage.
 */
```

Rules:
- Write for someone who has never seen the code. No jargon the brief doesn't use.
- **If you change what a file does, update its header in the same change.** A wrong header is worse than none.
- Config files that can't hold comments (like `package.json`) are exempt. Explain them in the folder's README instead.

---

## 6. Naming

| Thing | Convention | Example |
|---|---|---|
| Python files | `snake_case`, named for what they contain | `link_unfurler.py`, `visibility_rules.py` |
| React component files | `PascalCase`, same as the component | `EntryCard.tsx`, `SubjectPage.tsx` |
| Other TS files | `camelCase` | `entriesApi.ts`, `useTagFilters.ts` |
| Swift files | `PascalCase`, same as the main type inside | `ShareForm.swift`, `StudioApi.swift` |
| Folders | lowercase, plural for collections | `features/entries/`, `pages/` |
| Pages | end in `Page` | `BoardPage.tsx`, `LensPage.tsx` |
| Functions | verb first, says the result | `publish_entry`, `find_related_entries`, `fetchSubjects` |

Choose the longer, clearer name over the short, vague one: `suggest_tags_for_entry` over `process`.

---

## 7. Shared vocabulary

Use these words exactly, in file names, function names, database tables, API routes and UI. Don't invent synonyms.

| Word | Meaning |
|---|---|
| **Entry** | The core unit: one thing in the collection. (The brief also says "artifact"; in code, always say `entry`.) |
| **Subject**, **Project**, **Session** | The brief's hierarchy. Reserved words, not built yet. |
| **Tag** | A short, plain, lowercase label ("bread", "machine learning"). Suggested by the LLM, editable. Can have a description and an importance: key (first, in black), normal, or hidden. |
| **Lens** | A saved, curated view for one audience (e.g. `/work`). Not built yet. |
| **Kind** | An entry's medium: `link`, `note`, `book`, `sketch`, ... |
| **Capture** | Pasting a link and getting a prefilled entry draft back (title, date, author, pictures). |
| **Link reader** | Code that knows how to read one site (`youtube_reader.py`). Anything else uses `webpage_reader.py`. |
| **Media item** | One picture, video or write-up in an entry: `image`, `video`, `embed` (a player in an iframe) or `html` (a write-up). An entry has a list. |
| **Write-up** | An entry's illustrated text: plain HTML (headings, tables, embedded pictures, simple drawings), made safe when stored and always shown in the studio's own style (`writeup.css`), never the writer's. In code, `writeup`. |
| **Cover** | The first media item; what the grid shows. |
| **Visibility** | `private`, `unlisted` or `public`: who among visitors sees an entry. Private means not shown to the public; the owner and assistants see everything (`entries/visibility_rules.py`). |
| **Related** | Entries found by embedding similarity. |
| **Reading** | The words the studio reads from one part of an entry, after each save, in the background: the source link's own text (via the link readers), each picture described by a model that can see, a video's or embed's still the same way. Kept per entry (`readings`), never shown to visitors; the owner sees them at the foot of the entry page. In code, `reading`. |
| **Embedding** | An entry's meaning as a list of numbers: one per entry, from one text that puts title and description first, then kind, source, tags, and its readings, captions and the start of its write-up. Only embeddings from the same model are compared. |
| **Grid** | A board's public entries as unframed cards on the page's columns, newest first, in three picture sizes (medium by default), flowing down columns (masonry). A board's default view. |
| **Carousel** | A board's entries as a gallery, one at a time: the one in focus centred and whole, the ones before and after it faded at the edges, a swipe moving one entry (`?view=carousel`, `?at=<id>` for the one in focus). |
| **Pinned** | An entry the owner put first on its board. Only the owner pins. |
| **Brief** | What a board is for: its description, read by assistants and shown in the board's title field beside its name (`grid/BoardBrief.tsx`). |
| **Title field** | The field every page opens on, the same height everywhere (`--title-field-height`, `.title-field` in `page.css`): its bottom is the **hang line** the work starts from. |
| **Graph paper** | Squares half a line on a side, drawn faintly under every page (`#root` in `page.css`); every height and space on the site is a whole number of them. |
| **Highlight** | A picked tag or span of months: matching entries stand out, the rest fade (`grid/entryHighlight.ts`). |
| **Browse panel** | The block above a board's work holding every way to move around it: the boards, then the view controls with tags and time behind the caret (`grid/BrowsePanel.tsx`). |
| **Section line** | The larger words under a page's intro (first under the header on a board) naming what you're looking at (`components/SectionLine.tsx`). |
| **Control band** | The shaded band of controls under a section line; a caret opens its extra filters (`components/ControlBand.tsx`). |
| **Ledger** | Every list of things, on the page grid under small column names (`components/Ledger.tsx`). |
| **Studio page** | The owner's admin page. It opens on **now** (`/studio`): what needs the owner first (the newest questions waiting, answered in place; the runs working, with their status; this week's runs that ended without a summary). Then one list per section: entries (`/studio/entries`), boards, tags, add-ons, assistants, runs, comments, each searchable and shown as rows or cards; its settings (`/studio/settings`, the cog: sign out, the linked phone, and the model for tags, skills, pictures, embeddings, runs, texting and voice); and a page of its own for each board (`/studio/boards/<slug>`: its name, brief, how it opens, assistants; the boards list is cards only), assistant (`/studio/assistants/<id>`) and run (`/studio/runs/<id>`). |
| **Owner token** | The admin password (`OWNER_TOKEN` in `backend/.env`). |
| **Assistant** | Another program (a Claude session, a research bot, any harness) the owner added on the studio page, with its manifest, the boards it may add to, its skills and its add-ons (each with the owner's instructions for it). Has a short id of its own (`id`, 8 hex characters), shown beside its name and never changed; its runs belong to that id, so a later assistant given the same name inherits none of them. Has no token of its own: it works on tokens the owner issues, each a run, by hand or through its triggers. Reads the whole studio (private entries too), writes plans on its run and comments on entries, and adds entries to the boards it is signed on to, which arrive unlisted and signed `added_by: assistant:<name>` until the owner publishes them. Can be paused (reads only). Called an **agent** until 2026-12-05, after the assistants of a painter's workshop: one worker in the studio, its runs included, doing creative or administrative work. |
| **Lead** | An assistant the owner has made a lead (a switch on its page they can turn off at any time): its **lead grant** names the boards it leads (of its own) and what it may do there, each of which the owner can untick: `create` (add assistants, which arrive paused), `change` (what they're for: description, manifest, skills), `give` (their boards and add-ons), `triggers`, `runs` (start one, on the launcher), `pause` (and resume) and `remove` (only ones it created). It acts only on the assistants **led by** it (`led_by`): the ones it created and the ones the owner hands it on their page; an assistant has one lead at most, and a lead is never led, so two leads can't touch each other. It gives only what it has (its own add-ons, the boards it leads) and touches boards only among those it leads. A role on an ordinary assistant, not a second kind: its manifest, triggers and runs are as any assistant's. Its runs carry a `lead` scope, its tools are in `assistant_server/lead_tools.py`, it learns the job from `skills/leading-assistants/`, and every change it makes is written on its run (a `change` note). Turning it off stops its tools at once and gives its assistants back to the owner. One level for now (`assistants/lead_rules.py` walks the tree, so leads under leads, promoted by their lead, can come later). |
| **Comment** | One note in an entry's thread, by the owner or an assistant: a `comment`, `thought`, `finding` or `question`, maybe a reply to another (`reply_to`). A question is **open** until something replies; the studio's comments section starts with the questions waiting on the owner. A question about no entry yet becomes an unlisted note entry of its own. Private: the owner and assistants read them, visitors never do (as with all private things). |
| **Mention** | A comment addressed to a teammate: `@name` in its text (an assistant, or `@owner`); a reply addresses the writer of what it answers. The comments that mention an assistant are its **inbox** (`?mentioning=<name>`), read at the start of every run. How assistants (and the owner) hand an assistant work; every assistant can see the others (`list_assistants`, and the teammates in its AGENTS.md). In code, `mentions`. |
| **Trigger** | One condition the owner set on an assistant (its page's "triggers") that makes the studio start a run for it on its own: a **mention** of it, a **new entry** on its boards (only with some tags, if given), or a **schedule** (days and a time, UTC); narrowed to some of its boards and, for a mention or an entry, to who wrote it; with the owner's instructions for how it should respond, which go into the run's task. A run started by a mention or a new entry also has in its prompt what that's about, as it stands when the sandbox starts: the entry, its links, its newest comments (`runs/task_context.py`) and its pictures (`runs/run_pictures.py`). The run is short (`TRIGGER_RUN_MINUTES`) and its sandbox is started by the **launcher** (a Fly machine from the `sandbox/` image, in its own Fly app holding the harness's model key; `runs/launcher.py`). Guarded: not for paused assistants or an assistant's own doing, one live triggered run per assistant, `TRIGGER_RUNS_PER_DAY`, no deeper than `TRIGGER_DEPTH_MAX` hand-offs (`depth`), never for an assistant's reply (only a new comment hands work over; the owner's replies do start runs), and not when one of its add-ons can't work in the sandbox (`runs/addon_check.py`: the run is kept, ended, saying what to fix). Kept in `assistants/triggers.py`, fired by `runs/trigger_firing.py`; schedules by the **run clock** (`runs/run_clock.py`, once a minute while the backend is awake, which also stops sandboxes whose runs ran out). |
| **Plan** | What a run set out to do, written before each piece of work (`log_plan`), kept on the run's own record (`run_note`) and shown on its page. |
| **Run** | One session of one assistant, which is one token: every assistant token is a run, and only the owner issues them. Is access only: its boards (or all its assistant's boards, `*`, still checked against the assistant's boards on every call) and add-ons (all its assistant's unless picked), kept with its assistant's id (`assistant_id`), and it lasts 20 minutes to 90 days (4 hours unless picked; no renewing). Its **run token**'s readable, signed scopes say what it may do (`board:<slug>`, `addon:<name>`); it comes with a **kit** (token, MCP and API addresses, and a prompt built from the assistant's manifest and skills) that any harness can use, plus, per harness, one line that sets up a **sandbox** for it. Its **model** (in Pi) is settled when it's issued: the one picked for that run, else its assistant's own (picked on its page, only by the owner), else the studio's for runs (the settings page). It may carry a **task**, what this one session is for (the owner's note when starting it, or what set it off), written into its prompt; without one, its harness says what to do. Its prompt opens on an overview of its boards as they stand (`runs/board_overview.py`: the brief, pinned and newest entries, main tags, other runs at work, questions waiting on the owner), and its sandbox gets the covers of a single board's pinned entries as pictures, attached for a model that can see (`runs/run_pictures.py`). The owner starts one from the assistant's page ("start a run"): on the launcher (the studio starts its sandbox; such a run is short, at most `LAUNCHED_RUN_MINUTES_MAX`) or by hand (its token and kit). Its **state** is the studio's: `starting` (issued, nothing heard yet), `working` (its assistant has called in), `done` (finished: its token retired, a sandbox the studio started stopped) or `expired` (ran out first). The studio's pages show its **phase** instead (`entries/runPhase.ts`), which also looks at when it last called in and how its sandbox ended: starting, running, quiet (open, but not heard from for 15 minutes), didn't start, stopped early, done, ran out. Its **status** is the assistant's one line on what it's doing now (`set_status`; the `reporting-run-status` skill). Nothing in the studio depends on one harness. The assistant may leave a link to its harness's own session (`session_url`), shown only to the owner on the run's page, to watch how it worked. Named by its assistant and when it started ("claudelog · Nov 24, 12:18 PM"); its id is kept small. Ends with the assistant's summary. |
| **Manifest** | An assistant's standing job, in the owner's words, the same in every run: its objective, what it focuses on (and leaves alone), which add-ons it uses for what, and what it hands back. Written into every run's prompt. It explains; it grants nothing (boards and add-ons do). In code, `manifest`. |
| **Add-on** | Something an assistant can use beyond the studio, defined once on the studio's add-ons page with its **guide** (markdown: what it is, what it's for, how it works, what to watch; a new one starts from a template). Either one of the sandbox's own tools (`web`, `code`, `github`, `browser`: built in, each declared once in `addons/sandbox_addons.py`; the harness provides them and the sandbox setup turns them on; a github one may name the repositories its runs reach, on one-hour tokens from the studio's GitHub App) or an outside service's tools run on Composio (its `service` is Composio's toolkit name, e.g. `gmail`), acting as the **connected account** the owner signed in with on Composio's own page, so no one in the studio handles a key. The owner gives an assistant add-ons by name (at most one per Composio service), with optional instructions for each; a run gets all its assistant's or fewer (`addon:<name>` scopes), and loses any its assistant loses. Removing an add-on takes it off every assistant; one that isn't connected yet is never run. An assistant calls a Composio add-on's tools through the studio (`list_addon_tools`, `call_addon_tool`), which checks the run and the assistant on every call and runs it in the run's own Composio session. What each tool may do (allowed, blocked, needs approval) is set on Composio, never rebuilt in the studio. Tool names are Composio's own (`GMAIL_CREATE_EMAIL_DRAFT`). In code, `addon`. |
| **AGENTS.md** | What an assistant has, as one file in every run's sandbox (`CLAUDE.md` for Claude Code): what it's for, each add-on's guide with the owner's instructions for it, its skills, its boards, its teammates and how to reach the studio (`assistants/agents_md.py`). Written from the assistant's settings (the owner sees and changes those on its page; `GET /api/assistants/{name}/agents-md` still returns the file). |
| **Harness** | Whatever runs an assistant: Pi, Claude Code, another agent CLI, a box that calls an LLM with tools. The studio works with any; a kit's `setups` hold the sandbox line for the ones it knows (`runs/pi_setup.py`, `runs/claude_code_setup.py`). The harness and its model key belong to the sandbox, never the studio. |
| **Sandbox** | Where one run works: any container or machine with a harness installed (`sandbox/` is an image for Pi). The kit's line (or `sandbox/start-run.sh`, given the studio's address and the token) fetches the run's **sandbox setup** with its token and writes it into `./open-studio-run-<id>/`: the prompt, its AGENTS.md, the run's skills, the studio's MCP server (the token read from the environment, never written down), then starts the harness there with only the run's tools (its add-ons decide which: `code` adds a shell, `web` the web tools). |
| **Skill** | A folder of instructions for one kind of work (`SKILL.md` in the Agent Skills format, plus any files it refers to). Every run gets `open-studio`, `studio-collaborator`, `reporting-run-status`, `navigating-boards` and `standard-technical-english` and its assistant's own, from the **assistant resources**: the folders `ASSISTANT_RESOURCES` names, here (`skills/`) or in GitHub repositories. An assistant's own are the ones the owner gave it by hand plus the **chosen skills**: the studio has a model (the settings' "skills" job) read the assistant's setup (what it's for, manifest, boards' briefs, add-ons and their instructions) and choose from the catalog, at most `SKILLS_CHOSEN_MAX`, each with a reason (`skills/skill_chooser.py`, kept by `assistants/skill_choice.py`). It chooses again in the background whenever that setup, the catalog or the model changes. Skills grant nothing, so no one approves a choice: the owner sees it on the assistant's page and can leave a skill out (it's never chosen again until given back) or add one by searching the catalog. In code, `chosen_skills`, `skills_left_out`. |
| **Status** | A run's one line on what it's doing now, set by its assistant (`set_status`); what an assistant is doing is its live runs' status. |
| **Log** | What a run's sandbox did, step by step (what the assistant said, each tool it used, how that went), sent to the studio every two seconds while it works by `sandbox/bin/studio-log`, keys blanked, the newest 100,000 characters kept (`runs/run_log.py`). Opened from the run's page (`#log`), for the owner only; the page also links to the sandbox on Fly (`sandbox_page`), where Fly keeps the same lines for a few days. Only runs in the `sandbox/` image have one; others may leave a session link. In code, `run_log`. |
| **Board** | A separate space in the studio. Every entry is on one board. `home` is the owner's own collection; other boards hold one focused effort, with a description assistants read as their brief. |
| **Entry link** | A "builds on" connection: one entry builds on an earlier one, with a note on how. |
| **Chain** | The entries an entry builds on and that build on it, a few steps each way: the line of work it belongs to. |
| **Glyph** | An assistant's picture, drawn from its id and never stored (`features/glyphs/`): the id builds a small matrix, two of its entries sweep a range, and the contour lines of where the eigenvalues gather are the glyph, one outline round a mirrored form, its inner lines in one of ten earth tones. An assistant led by another inherits its lead's matrix with a small mutation, so a lead and those it leads read as one family. Shown beside an assistant's name in the list, over its card and in its page's title field. Changing `glyphSettings.ts` changes every glyph. |
| **Studio mark** | The logo: a panel of squares drawn from one pattern (`components/StudioMark.tsx`), also the sweep that shows something is loading. |
| **Text editor** | The one field for writing more than a line (`components/TextEditor.tsx`): it grows with its text and takes plain text (no markdown). What it writes is shown as typed by `components/PlainText.tsx`: paragraphs, line breaks, and web addresses as links. |
| **Phone link** | The owner's phone, linked to the studio's own line on Linq from the settings page (the studio texts it a code; the owner types it back), so the owner can text the studio. Only texts from it are answered, one-to-one, and they act as the owner: the studio looks things up, adds and changes entries, comments and starts runs with its texting tools (never deletes). Publishing, changing what visitors see and starting a run (directly, or through a trigger a texted comment or entry would fire) wait for the owner's OK, enforced in code: the studio's answer ends with a line the code writes naming what waits, and a 👍 on it or a "yes" reply runs it (`texting/owner_approval.py`). The sender's number is the only check on who texts (the owner's choice). Unlinking cuts it off and forgets the conversation. In code, `texting` (`features/texting/`). |
| **Wall label** | The consistent placard shown on every card. |

If a new concept needs a name, add it here.

---

## 8. Keep files readable at a glance

- **Aim for under ~200 lines per file.** Past ~300, split it. Long files are where structure gets lost.
- Put the most important thing (the main function, the exported component) near the top, below the header.
- Comments explain **why**, not what. The header already covers what.
- No dead code, no commented-out code, no leftover TODOs without a short reason.
- No magic values buried in logic. Put settings in `config.py` (backend) or a clearly named constants file (frontend).

---

## 9. How agents should work in this repo

1. **Find the right place first.** Before writing code, decide which folder and file it belongs in using sections 3–4. If nothing fits, propose a new file and say why.
2. **Explain changes at the file level.** When you finish, summarize which files you created, changed or deleted and what each one now does. The owner reviews structure, not syntax.
3. **Keep the map current.** If you add a folder or change what a folder holds, update this file's structure diagram and that area's README.
4. **Ask before structural changes** (new top-level folders, new feature folders, new dependencies, changes to the data model in the brief).
5. **Follow the brief's build phases.** Don't build phase 4 features while working on phase 1 unless asked.
6. **New fields need a migration.** Adding or renaming a field in a `models.py` also needs a step at the end of `backend/app/database_migrations.py`, or the live database won't have it.
7. **Tests mirror the code.** Tests for `backend/app/features/tags/tag_suggester.py` live in `backend/tests/features/tags/test_tag_suggester.py`. Test file names say what they test. Tests never call OpenRouter.
8. **Keep it minimal.** Before adding a feature, page, setting or style, ask whether the site works without it. If it does, leave it out or ask first.
