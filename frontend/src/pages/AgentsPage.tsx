/**
 * AgentsPage ( /agents, /agents/who ): what the agents are doing, in the
 * open, laid out like every page: an intro, a section line, controls, then
 * one list.
 *
 *   log   ( /agents )      the agent log, newest first: their plans,
 *                          thoughts, findings and questions, with a search
 *                          and, behind a caret, agent / board / type
 *                          (AgentLogBand; every pick in the URL)
 *   who   ( /agents/who )  every agent: what it's doing now, its boards,
 *                          when it was last seen
 *
 * More lines load a page at a time; the small studio mark sweeps in place
 * of "more" while they come, and the large one holds the list until its
 * first lines are in. Adding and removing agents is in the
 * studio (/studio/agents).
 */

import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { fetchAgentLog } from "../api/agentLogApi";
import { fetchAgents } from "../api/agentsApi";
import { fetchBoards } from "../api/boardsApi";
import { LabelRow } from "../components/LabelRow";
import { LoadingMark } from "../components/LoadingMark";
import { LoadingWord } from "../components/LoadingWord";
import { SectionLine } from "../components/SectionLine";
import { SiteFooter } from "../components/SiteFooter";
import { AgentList } from "../features/agents/AgentList";
import { AgentLog } from "../features/agents/AgentLog";
import { AgentLogBand } from "../features/agents/AgentLogBand";
import { useLogFilters } from "../features/agents/useLogFilters";
import type { Agent, LogLine } from "../types/agent";
import type { Board } from "../types/entry";

const PAGE_SIZE = 50;

export function AgentsPage() {
  const section = useParams().section === "who" ? "who" : "log";
  const filters = useLogFilters();
  const { agent, board, type, query, run, mentioning, replyTo } = filters;
  // null while on its way, so the large studio mark can hold its place.
  const [agents, setAgents] = useState<Agent[] | null>(null);
  const [boards, setBoards] = useState<Board[]>([]);
  const [lines, setLines] = useState<LogLine[] | null>(null);
  const [hasMore, setHasMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const knownAgents = agents ?? [];

  useEffect(() => {
    fetchAgents().then(setAgents).catch(console.error);
    fetchBoards().then(setBoards).catch(console.error);
  }, []);

  useEffect(() => {
    setLines(null);
    fetchAgentLog({ agent, board, type, q: query, run, mentioning, reply_to: replyTo })
      .then((page) => {
        setLines(page);
        setHasMore(page.length === PAGE_SIZE);
      })
      .catch((error) => {
        console.error(error);
        setLines([]);
      });
  }, [agent, board, type, query, run, mentioning, replyTo]);

  const loadMore = () => {
    const before = lines?.[lines.length - 1]?.created_at;
    setLoadingMore(true);
    fetchAgentLog({ agent, board, type, q: query, run, mentioning, reply_to: replyTo, before })
      .then((page) => {
        setLines((shown) => [...(shown ?? []), ...page]);
        setHasMore(page.length === PAGE_SIZE);
      })
      .catch(console.error)
      .finally(() => setLoadingMore(false));
  };

  const sections = [
    { key: "log", label: "log", to: "/agents" },
    { key: "who", label: "who", to: "/agents/who", count: knownAgents.length || undefined },
  ];

  return (
    <>
      <main>
        <LabelRow className="intro-row">
          <p className="display">What the agents are working on.</p>
        </LabelRow>
        <SectionLine label="Agents" sections={sections} current={section} />
        {section === "log" && (
          <>
            <AgentLogBand agents={knownAgents} boards={boards} filters={filters} />
            <LabelRow wide>
              {lines === null && <LoadingMark />}
              {lines && <AgentLog lines={lines} narrowed={filters.hasFilters} />}
              {hasMore && !loadingMore && (
                <button type="button" className="quiet" onClick={loadMore}>
                  more
                </button>
              )}
              {loadingMore && <LoadingWord />}
            </LabelRow>
          </>
        )}
        {section === "who" && (
          <LabelRow wide>
            {agents === null && <LoadingMark />}
            <AgentList agents={knownAgents} />
          </LabelRow>
        )}
      </main>
      <SiteFooter />
    </>
  );
}
