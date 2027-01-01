/**
 * StudioPage ( /studio, /studio/<section>, /studio/<section>/<id> ): the
 * owner's studio, laid out like every page: a section line, controls,
 * then one list (an assistant's or a run's page has its name as a title
 * field under the section line, as a board does). Asks the owner to sign in once (OwnerSignInForm).
 * The sections, each with its count:
 *
 *   now      ( /studio )          what needs you first: the questions waiting,
 *                                 the runs going now, and this week's runs
 *                                 that ended without a summary (StudioNow);
 *                                 an old /studio?q= or ?view= link (from when
 *                                 /studio was entries) goes to entries
 *   entries  ( /studio/entries )  every entry, to edit or delete, as rows or
 *                                 the picture grid; the plus opens the entry
 *                                 form (?add)
 *   boards   ( /studio/boards )   every board, as cards; add one
 *     one    ( /studio/boards/<slug> )  its page: name, brief, how it opens,
 *                                 its assistants, newest entries, delete
 *   tags     ( /studio/tags )     describe and rank each tag
 *   add-ons  ( /studio/addons )   what assistants can be given beyond the studio,
 *                                 each defined once: its guide, the account it
 *                                 acts as (connected on Composio's page)
 *   assistants ( /studio/assistants )  every assistant, as a tree of teams or cards; add
 *                                 one (/studio/agents, its old address, leads here)
 *     one    ( /studio/assistants/<id> )  its page: start a run, change, pause;
 *                                 now · what it's for · triggers · runs ·
 *                                 comments · AGENTS.md, each in a frame
 *   runs     ( /studio/runs )     every token issued (each is a run), named by
 *                                 its assistant and when it started, the newest
 *                                 100 ("100+"); ?assistant= shows one assistant's
 *                                 own newest (useAssistantRuns)
 *     one    ( /studio/runs/<id> )  its page: its summary, plans, entries,
 *                                 comments and the link to watch its session
 *                                 (an older run is asked for by its id, useStudioRun)
 *   comments ( /studio/comments ) what assistants wrote on entries: the questions
 *                                 waiting on you (their count is the section's),
 *                                 or every comment
 *   settings ( /studio/settings ) the cog at the end of the line: signing out
 *
 * The lists are loaded by useStudioLists, the ones the open section shows
 * first (SECTION_LISTS); the large studio mark holds the section until its
 * own list is in. On an assistant's or a run's page its
 * name is set large in a title field under the section line (an
 * assistant's beside its glyph), and its
 * section stays picked. Every section's list
 * can be searched (?q=, plain words) and shown as rows or as cards
 * (?view=grid); search keeps the view and the view keeps the search. Adding and
 * editing an entry happen in the form that opens over the page
 * (features/studio/EntryFormModal.tsx). Linked as "owner" ("studio" once
 * signed in) in the header.
 */

import { useState } from "react";
import { Icon } from "../components/Icon";
import { Navigate, useParams, useSearchParams } from "react-router-dom";
import { isOwnerSignedIn, signOwnerOut } from "../api/ownerSignIn";
import { LabelRow } from "../components/LabelRow";
import { LoadingMark } from "../components/LoadingMark";
import { SectionLine } from "../components/SectionLine";
import { SiteFooter } from "../components/SiteFooter";
import { AddonManager } from "../features/studio/AddonManager";
import { AssistantDetail } from "../features/studio/AssistantDetail";
import { AssistantManager } from "../features/studio/AssistantManager";
import { BoardDetail } from "../features/studio/BoardDetail";
import { BoardManager } from "../features/studio/BoardManager";
import { CommentIndex } from "../features/studio/CommentIndex";
import { EntryIndex } from "../features/studio/EntryIndex";
import { countRuns } from "../features/studio/countRuns";
import { formatRunName } from "../features/studio/formatRunName";
import { OwnerSignInForm } from "../features/studio/OwnerSignInForm";
import { RunDetail } from "../features/studio/RunDetail";
import { RunList } from "../features/studio/RunList";
import { StudioNow } from "../features/studio/StudioNow";
import { StudioSettings } from "../features/studio/StudioSettings";
import { TagNotesEditor } from "../features/studio/TagNotesEditor";
import type { Entry } from "../types/entry";
import { useAssistantRuns } from "../features/studio/useAssistantRuns";
import { AssistantGlyph } from "../features/glyphs/AssistantGlyph";
import { useEntryFormParam } from "../features/studio/useEntryFormParam";
import { useStudioRun } from "../features/studio/useStudioRun";
import { useStudioLists, type StudioList } from "../features/studio/useStudioLists";

const SECTIONS = ["now", "entries", "boards", "tags", "addons", "assistants", "runs", "comments", "settings"] as const;
type Section = (typeof SECTIONS)[number];
// The lists each section shows (an assistant's or a run's own page: ITEM_LISTS), asked for before the
// others so a slow connection isn't shared with lists the section doesn't show (useStudioLists).
const SECTION_LISTS: Record<Section, StudioList[]> = {
  now: ["runs", "waiting", "assistants"],
  entries: ["entries"],
  boards: ["boards", "entries"],
  tags: ["tags"],
  addons: ["addons", "assistants"],
  assistants: ["assistants", "boards", "addons", "runs"],
  runs: ["runs", "assistants"],
  comments: ["waiting"],
  settings: [],
};
const ITEM_LISTS: Partial<Record<Section, StudioList[]>> = { runs: ["runs"], boards: ["boards", "entries", "assistants"] };

// How a section is written, where it isn't its address.
const SECTION_LABELS: Partial<Record<Section, string>> = { addons: "add-ons" };

export function StudioPage() {
  const { section: asked, item } = useParams();
  const section: Section = asked && SECTIONS.includes(asked as Section) ? (asked as Section) : "now";
  const [params, setParams] = useSearchParams();
  const query = params.get("q") ?? "";
  const runAssistant = params.get("assistant") ?? "";
  const [signedIn, setSignedIn] = useState(isOwnerSignedIn());
  const lists = useStudioLists(signedIn, (item && ITEM_LISTS[section]) || SECTION_LISTS[section]);
  const { entries, boards, tags, addons, assistants, runs, waiting, reload, refresh } = lists;
  const { openEntryEdit } = useEntryFormParam();

  const assistant = section === "assistants" && item ? assistants?.find((one) => one.id === item) : undefined;
  const board = section === "boards" && item ? boards?.find((one) => one.slug === item) : undefined;
  const run = useStudioRun(section === "runs" ? item : undefined, runs);
  const assistantRuns = useAssistantRuns(section === "runs" ? runAssistant : "", runs);
  // An assistant's or a run's page is titled by it; one that isn't there (yet) says so once it's known.
  const missing =
    (section === "assistants" && item && assistants && !assistant) ||
    (section === "boards" && item && boards && !board) ||
    (section === "runs" && item && run === null);
  // Only an assistant's, a board's or a run's page has an intro (its name); a section starts with its line.
  const title = assistant ? assistant.name : board ? board.name : run ? formatRunName(run) : null;

  // Keeps the rest of the address (?view=grid, ?show=), so searching never changes the view.
  const search = (words: string) =>
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        if (words) next.set("q", words);
        else next.delete("q");
        return next;
      },
      { replace: true },
    );
  const signOut = () => {
    signOwnerOut();
    setSignedIn(false);
  };
  const counts: Record<Section, number | string | undefined> = {
    now: undefined,
    entries: entries?.length,
    boards: boards?.length,
    tags: tags?.length,
    addons: addons?.length,
    assistants: assistants?.length,
    runs: runs ? countRuns(runs) : undefined,
    comments: waiting ? `${waiting} waiting` : undefined,
    settings: undefined,
  };
  const sections = SECTIONS.map((key) => ({
    key,
    label: key === "settings" ? <Icon name="settings" /> : (SECTION_LABELS[key] ?? key),
    name: key === "settings" ? "settings" : undefined,
    to: key === "now" ? "/studio" : `/studio/${key}`,
    count: counts[key],
  }));
  // An older run's page waits for the run itself, asked for by its id. "now" holds its own studio mark
  // (StudioNow), so its questions are asked for at once rather than after the runs.
  const loaded =
    { now: [], entries, boards, tags, addons, assistants, runs, comments: [], settings: [] }[section] !== null && run !== undefined;

  // Assistants were called agents until 2026-12-05; their old addresses still arrive.
  // Before "now", /studio was the entries list: an old link that searches or picks a view still goes there.
  if (!asked && (params.has("q") || params.has("view"))) return <Navigate replace to={`/studio/entries?${params}`} />;
  if (asked === "agents") return <Navigate replace to={`/studio/assistants${item ? `/${item}` : ""}`} />;

  return (
    <>
      <main>
        {!signedIn && (
          <header className="title-field">
            <h1 className="display title-field-title">Studio</h1>
            <div className="title-field-foot">
              <OwnerSignInForm onSignedIn={() => setSignedIn(true)} />
            </div>
          </header>
        )}
        {signedIn && (
          <>
            <SectionLine label="Studio" sections={sections} current={section} rule="none" />
            {title && (
              <header className="title-field">
                <div className="title-field-title title-field-named">
                  <h1 className="display">{title}</h1>
                  {assistant && assistants && (
                    <AssistantGlyph assistant={assistant} assistants={assistants} pixels={80} className="title-field-glyph" />
                  )}
                </div>
              </header>
            )}
            {!loaded && <LoadingMark />}
            {missing && (
              <LabelRow wide>
                <p className="quiet">Nothing here: it may have been removed.</p>
              </LabelRow>
            )}
            {section === "now" && <StudioNow runs={runs} assistants={assistants ?? []} waiting={waiting} onAnswered={() => refresh("waiting")} />}
            {section === "entries" && entries && (
              <EntryIndex
                entries={entries}
                query={query}
                onSearch={search}
                onEdit={(entry) => openEntryEdit(entry.id)}
                onChanged={reload}
              />
            )}
            {section === "boards" && !item && boards && entries && (
              <BoardManager
                boards={boards}
                entryCounts={countByBoard(entries)}
                query={query}
                onSearch={search}
                onChanged={reload}
              />
            )}
            {board && entries && assistants && (
              <BoardDetail key={board.slug} board={board} entries={entries} assistants={assistants} onChanged={reload} />
            )}
            {section === "tags" && tags && <TagNotesEditor tags={tags} query={query} onSearch={search} />}
            {section === "addons" && addons && assistants && (
              <AddonManager addons={addons} assistants={assistants} query={query} onSearch={search} onChanged={reload} />
            )}
            {section === "assistants" && !item && assistants && boards && addons && (
              <AssistantManager
                assistants={assistants}
                boards={boards}
                addons={addons}
                runs={runs ?? []}
                runsLoaded={runs !== null}
                query={query}
                onSearch={search}
                onChanged={reload}
              />
            )}
            {assistant && assistants && boards && addons && runs && (
              <AssistantDetail assistant={assistant} assistants={assistants} boards={boards} addons={addons} runs={runs} onChanged={reload} />
            )}
            {section === "runs" && !item && runs && (
              <RunList
                runs={runAssistant ? (assistantRuns ?? []) : runs}
                assistants={assistants ?? []}
                allRuns={runs}
                assistant={runAssistant || undefined}
                query={query}
                onSearch={search}
              />
            )}
            {run && <RunDetail run={run} entries={entries} onDeleted={reload} />}
            {section === "comments" && <CommentIndex onAnswered={() => refresh("waiting")} />}
            {section === "settings" && <StudioSettings onSignOut={signOut} />}
          </>
        )}
      </main>
      <SiteFooter />
    </>
  );
}

/** How many entries each board holds, by its slug. */
function countByBoard(entries: Entry[]): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const entry of entries) counts[entry.board] = (counts[entry.board] ?? 0) + 1;
  return counts;
}
