# Open PRs raised this week (Dec 14–18), plus #121 from Dec 11

Each branch was run locally on seeded demo data and screenshotted as the owner, at 1440×900 unless noted.
"Before" is `main`.

| PR | What you get | Kind | Can it merge? | My recommendation |
|---|---|---|---|---|
| [#134](https://github.com/CollinWen/open-studio/pull/134) Gzipped API replies | Pages load faster (studio lists 372 → 57 KB) | Speed only, nothing changes on screen | Clean, no conflicts. One header comment is wrong | **Take it.** Fix one comment, then merge |
| [#129](https://github.com/CollinWen/open-studio/pull/129) Answer in the comments list | Reply to a waiting question without opening its entry | New way of working | Clean, no conflicts | **Take it**, with two small fixes |
| [#127](https://github.com/CollinWen/open-studio/pull/127) Studio opens on "now" (draft) | `/studio` opens on what's waiting on you, what's running, what ended quietly | New first page for the studio (and the iPhone app) | Clean, but a draft with 6 review points | **Your call.** Worth it if you agree it should be the default |
| [#121](https://github.com/CollinWen/open-studio/pull/121) Add-on permissions ("the door") | Each add-on action is on / ask / off per assistant, every call is logged, "ask" calls wait for your approval | Big feature: permissions, a data change, paid search | **Conflicts** with main, plus a security hole | **Your call.** Don't merge as it is |

Older open PRs not covered: #106 (skills search idea, Dec 8) and #70 (session link, Nov 25).

---

## #134: Gzipped API replies (speed only)

**What it is:** one line in `backend/app/main.py` turns on FastAPI's built-in gzip. Nothing changes on screen. Every page downloads about 6× less data.

| page (slow connection) | main | branch |
|---|---|---|
| `/studio/assistants` | 2.85 s | 1.84 s |
| `/studio` | 2.30 s | 1.74 s |
| a board (`/`) | 1.72 s | 1.34 s |

**To merge:** the file header and PR body say the assistant server (`/mcp`) is left uncompressed. It isn't, and that's fine: MCP clients decode gzip, and the reviewer checked that tools still work. Correct the comment. Optionally add a test for `/mcp`.
**One open question:** Cloudflare may already compress `api.collinwen.com`. If it does, this gains little in production but does no harm. To check:

```bash
curl -sI -H 'Accept-Encoding: gzip' https://api.collinwen.com/api/boards
```

Look for `content-encoding` in the reply.

---

## #129: Answer a question right in the comments list

**What it is:** each question waiting on you gets a quiet **reply** under it in `/studio/comments`. Click it, type, and press ⌘/Ctrl Enter. The row says "answered just now" and the waiting count drops. You no longer go to the entry page and back for each answer.

Before (main): questions are listed, but each answer means a trip to the entry page.
![before](shots/129-before-comments-list.png)

After: "reply" opened under the first question.
![field open](shots/129-after-2-field-open.png)

After sending: the row reads "answered just now" and the count goes from 4 to 3 waiting.
![answered](shots/129-after-4-answered.png)

**To merge (from review, both small):**
1. Each answer reloads every studio list (all entries, boards, tags, …) when only the waiting count changed. Refresh only the count. This matters if you answer many questions in a row.
2. A long question is cut to 3 lines, even while you answer it. Show the whole question while its reply field is open.
3. Optional: the send button also says "reply". "send" would tell the two apart.

**Your decisions:** do you want answering here at all (you lose the thread around the question)? Is one extra line per row an acceptable cost?

---

## #127: The studio opens on "now" (draft)

**What it is:** a new first section, **now**, which `/studio` opens on. It shows three short lists: *Waiting on you* (the 5 newest questions), *Working now* (live runs) and *Ended without a summary this week*. The entries list moves to `/studio/entries`. The iPhone app also opens here.

Before (main): `/studio` opens on the long entries list.
![before](shots/127-before-studio-opens-on-entries.png)

After: everything that needs you is on one screen.
![after](shots/127-after-studio-opens-on-now.png)

Phone: [127-after-phone.png](shots/127-after-phone.png)

**To merge (from review):**
1. Old links such as `/studio?q=bread` now land on "now" and lose their search. Redirect them to `/studio/entries`.
2. The section heights are off the 10 px grid (CLAUDE.md requires whole squares).
3. "Ended quietly" counts from when a run *started*, not when it ended, so it misses long runs.
4. It downloads every open question (361 at scale) to show 5. Add a limit.
5. Update CLAUDE.md, which still says the studio opens on entries.
6. "Working now" shows "no summary yet" on every row (visible in the screenshot). Show the run's status line instead.

**Fits with #129:** the "Waiting on you" list could take the same in-place reply. Questions would then be answered where the studio opens.
**Your decisions:** should "now" be the default page? Is "ended without a summary" the right meaning of "needs a look"?

---

## #121: Add-on permissions and call log ("the door")

**What it is:** a large change (+1,696 / −338 lines, 53 files). Three parts:
- **On / ask / off per action, per assistant.** These replace "has the add-on = can do everything".
- **A log of every add-on call** on the run's page: done, failed, refused or waiting. A waiting call has **approve / decline**.
- **Two built-in studio add-ons:** `search` (web search on your OpenRouter key, so on your bill) and `read` (fetch a link's text).

Assistant page: each add-on's actions with on · ask · off (here *Read a link* is "ask" and *Search the web* is "on").
![picks](shots/121-after-assistant-page-picks.png)

Run page: the new "Add-on calls" log. It has one refused call (Gmail, off), one waiting on you with approve / decline, and two that failed here only because this local copy has no keys or network.
![calls](shots/121-after-run-page-call-record.png)

**Blocking problems:**
1. **Security:** `READ_LINK` fetches any URL from the backend's own network. The reviewer read `http://localhost:8000/api/assistants` through it. Before merging, refuse private, loopback and internal addresses (also after redirects) and cap the response size.
2. **Merge conflicts** with main in `frontend/src/api/assistantsApi.ts` and `frontend/src/types/assistant.ts`. They come from #122 (lists without manifests). The PR shows "dirty" on GitHub.
3. **On deploy, existing assistants lose all their Composio actions.** Every action starts "off". Either carry the current access over or say so clearly.
4. **"Waiting on you" calls show only on the run's page.** They aren't counted with your waiting questions, so a short run will likely end before you see them.
5. Smaller points: a lead's picks aren't narrowed on the assistants it leads; meaningless picks can be saved; `AddonCall` names both a table and a request body.

**Your decisions:** do you want the studio to run search and read itself, on your key? Should existing access carry over as "on"? Should waiting calls appear with waiting questions?

---

## Suggested order

1. **#134:** fix one comment, merge. Low risk.
2. **#129:** fix the reload and the 3-line clamp, merge.
3. **#127:** if you want "now" as the default, fix points 1–6 and give its "Waiting on you" the in-place reply from #129.
4. **#121:** decide on the direction first. If yes: SSRF fix, conflict fix, a migration choice and a studio-wide waiting count, then a fresh review.
