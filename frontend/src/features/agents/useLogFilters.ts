/**
 * useLogFilters: what the agent log on /agents is narrowed to, kept in the
 * URL so any view of it is a link: ?agent=, ?board=, ?type= (plan, thought,
 * finding, question, status), ?q= (words in the text), ?run= (one run's
 * lines, linked from the studio's runs list), ?mentioning= (the lines
 * addressed to one agent: its inbox) and ?reply_to= (the answers to one line).
 *
 * Used by AgentsPage and AgentLogBand.
 */

import { useSearchParams } from "react-router-dom";
import type { LogLineType } from "../../types/agent";

export const LINE_TYPES: LogLineType[] = ["plan", "thought", "finding", "question", "status"];
const FILTERS = ["agent", "board", "type", "q", "run", "mentioning", "reply_to"] as const;
type Filter = (typeof FILTERS)[number];

export function useLogFilters() {
  const [params, setParams] = useSearchParams();
  const agent = params.get("agent") ?? "";
  const board = params.get("board") ?? "";
  const typeParam = params.get("type") as LogLineType | null;
  const type: LogLineType | "" = typeParam && LINE_TYPES.includes(typeParam) ? typeParam : "";
  const query = params.get("q") ?? "";
  const run = params.get("run") ?? "";
  const mentioning = params.get("mentioning") ?? "";
  const replyTo = params.get("reply_to") ?? "";

  /** Set one filter (empty removes it). Typing replaces history instead of adding to it. */
  const setFilter = (name: Filter, value: string) =>
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        if (value) next.set(name, value);
        else next.delete(name);
        return next;
      },
      { replace: name === "q" },
    );

  const clearFilters = () => setParams({});
  const hasFilters = Boolean(agent || board || type || query || run || mentioning || replyTo);

  return { agent, board, type, query, run, mentioning, replyTo, setFilter, clearFilters, hasFilters };
}
