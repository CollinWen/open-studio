/**
 * StudioPage ( /studio, /studio/<section>, /studio/<section>/<id> ): the
 * owner's studio, laid out like every page: a section line, controls,
 * then one list (an agent's or a run's page has its name as an intro first). Asks the owner to sign in once (OwnerSignInForm).
 * The sections, each with its count:
 *
 *   entries  ( /studio )          every entry, to edit or delete, as rows or
 *                                 the picture grid; the plus opens the entry
 *                                 form (?add)
 *   boards   ( /studio/boards )   add a board, change its name or brief
 *   tags     ( /studio/tags )     describe and rank each tag
 *   add-ons  ( /studio/addons )   what agents can be given beyond the studio,
 *                                 each defined once: its guide, the account it
 *                                 acts as (connected on Composio's page)
 *   agents   ( /studio/agents )   every agent, as rows or cards; add one
 *     one    ( /studio/agents/<id> )  its page: change, pause, issue tokens;
 *                                 its facts and manifest, latest runs and comments
 *   runs     ( /studio/runs )     every token issued (each is a run), named by
 *                                 its agent and when it started; ?agent=
 *                                 narrows to one agent
 *     one    ( /studio/runs/<id> )  its page: its summary, plans, entries,
 *                                 comments and the link to watch its session
 *   comments ( /studio/comments ) what agents wrote on entries: the questions
 *                                 waiting on you (their count is the section's),
 *                                 or every comment
 *   settings ( /studio/settings ) the cog at the end of the line: the accent
 *                                 color, and signing out
 *
 * The lists are loaded by useStudioLists; the large studio mark holds the
 * section until its own list is in. On an agent's or a run's page the
 * intro is its name, and its section stays picked. Every section's list
 * can be searched (?q=, plain words) and shown as rows or as framed cards
 * (?view=grid); search keeps the view and the view keeps the search. Adding and
 * editing an entry happen in the form that opens over the page
 * (features/studio/EntryFormModal.tsx). Linked as "owner" ("studio" once
 * signed in) in the header.
 */

import { useState } from "react";
import { Icon } from "../components/Icon";
import { useParams, useSearchParams } from "react-router-dom";
import { isOwnerSignedIn, signOwnerOut } from "../api/ownerSignIn";
import { LabelRow } from "../components/LabelRow";
import { LoadingMark } from "../components/LoadingMark";
import { SectionLine } from "../components/SectionLine";
import { SiteFooter } from "../components/SiteFooter";
import { AddonManager } from "../features/studio/AddonManager";
import { AgentDetail } from "../features/studio/AgentDetail";
import { AgentManager } from "../features/studio/AgentManager";
import { BoardManager } from "../features/studio/BoardManager";
import { CommentIndex } from "../features/studio/CommentIndex";
import { EntryIndex } from "../features/studio/EntryIndex";
import { formatRunName } from "../features/studio/formatRunName";
import { OwnerSignInForm } from "../features/studio/OwnerSignInForm";
import { RunDetail } from "../features/studio/RunDetail";
import { RunList } from "../features/studio/RunList";
import { StudioSettings } from "../features/studio/StudioSettings";
import { TagNotesEditor } from "../features/studio/TagNotesEditor";
import type { Entry } from "../types/entry";
import { useEntryFormParam } from "../features/studio/useEntryFormParam";
import { useStudioLists } from "../features/studio/useStudioLists";

const SECTIONS = ["entries", "boards", "tags", "addons", "agents", "runs", "comments", "settings"] as const;
type Section = (typeof SECTIONS)[number];
// How a section is written, where it isn't its address.
const SECTION_LABELS: Partial<Record<Section, string>> = { addons: "add-ons" };

export function StudioPage() {
  const { section: asked, item } = useParams();
  const section: Section = asked && SECTIONS.includes(asked as Section) ? (asked as Section) : "entries";
  const [params, setParams] = useSearchParams();
  const query = params.get("q") ?? "";
  const runAgent = params.get("agent") ?? "";
  const [signedIn, setSignedIn] = useState(isOwnerSignedIn());
  const lists = useStudioLists(signedIn);
  const { entries, boards, tags, addons, agents, runs, openQuestions, reload } = lists;
  const { openEntryEdit } = useEntryFormParam();

  const agent = section === "agents" && item ? agents?.find((one) => one.id === item) : undefined;
  const run = section === "runs" && item ? runs?.find((one) => one.id === item) : undefined;
  // An agent's or a run's page is titled by it; one that isn't there (yet) says so once its list is in.
  const missing = (section === "agents" && item && agents && !agent) || (section === "runs" && item && runs && !run);
  // Only an agent's or a run's page has an intro (its name); a section starts with its line.
  const title = agent ? agent.name : run ? formatRunName(run) : null;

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
  const waiting = openQuestions?.length;
  const counts: Record<Section, number | string | undefined> = {
    entries: entries?.length,
    boards: boards?.length,
    tags: tags?.length,
    addons: addons?.length,
    agents: agents?.length,
    runs: runs?.length,
    comments: waiting ? `${waiting} waiting` : undefined,
    settings: undefined,
  };
  const sections = SECTIONS.map((key) => ({
    key,
    label: key === "settings" ? <Icon name="settings" /> : (SECTION_LABELS[key] ?? key),
    name: key === "settings" ? "settings" : undefined,
    to: key === "entries" ? "/studio" : `/studio/${key}`,
    count: counts[key],
  }));
  const loaded = { entries, boards, tags, addons, agents, runs, comments: [], settings: [] }[section] !== null;

  return (
    <>
      <main>
        {title && (
          <LabelRow className="intro-row">
            <p className="display">{title}</p>
          </LabelRow>
        )}
        {!signedIn && (
          <LabelRow label="Owner token" className="intro-row">
            <OwnerSignInForm onSignedIn={() => setSignedIn(true)} />
          </LabelRow>
        )}
        {signedIn && (
          <>
            <SectionLine label="Studio" sections={sections} current={section} rule={title ? "single" : "none"} />
            {!loaded && <LoadingMark />}
            {missing && (
              <LabelRow wide>
                <p className="quiet">Nothing here: it may have been removed.</p>
              </LabelRow>
            )}
            {section === "entries" && entries && (
              <EntryIndex
                entries={entries}
                query={query}
                onSearch={search}
                onEdit={(entry) => openEntryEdit(entry.id)}
                onChanged={reload}
              />
            )}
            {section === "boards" && boards && entries && (
              <BoardManager
                boards={boards}
                entryCounts={countByBoard(entries)}
                query={query}
                onSearch={search}
                onChanged={reload}
              />
            )}
            {section === "tags" && tags && <TagNotesEditor tags={tags} query={query} onSearch={search} />}
            {section === "addons" && addons && agents && (
              <AddonManager addons={addons} agents={agents} query={query} onSearch={search} onChanged={reload} />
            )}
            {section === "agents" && !item && agents && boards && addons && (
              <AgentManager
                agents={agents}
                boards={boards}
                addons={addons}
                query={query}
                onSearch={search}
                onChanged={reload}
              />
            )}
            {agent && agents && boards && addons && runs && (
              <AgentDetail agent={agent} agents={agents} boards={boards} addons={addons} runs={runs} onChanged={reload} />
            )}
            {section === "runs" && !item && runs && (
              <RunList
                runs={runAgent ? runs.filter((one) => one.agent === runAgent) : runs}
                agent={runAgent || undefined}
                query={query}
                onSearch={search}
              />
            )}
            {run && entries && <RunDetail run={run} entries={entries} />}
            {section === "comments" && <CommentIndex />}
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
