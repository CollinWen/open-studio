/**
 * useAgentWindowParam: which of the studio's agent windows is open, read
 * from the URL, so each can be linked to: `?add-agent`, `?agent=<name>`
 * (change one), `?agents-md=<name>` (read the AGENTS.md its runs get),
 * `?issue=<name>` (start a run for it), `?add-trigger` (add a trigger to the
 * agent whose page it is) and `?trigger=<id>` (change one of its triggers).
 * Opening and closing replaces the address instead of adding to the history.
 * A token, once issued, is never put in the URL.
 *
 * Used by AgentWindows, and by AgentManager and AgentDetail to open them.
 */

import { useSearchParams } from "react-router-dom";

export function useAgentWindowParam() {
  const [params, setParams] = useSearchParams();

  const change = (update: (next: URLSearchParams) => void) =>
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        next.delete("add-agent");
        next.delete("agent");
        next.delete("agents-md");
        next.delete("issue");
        next.delete("add-trigger");
        next.delete("trigger");
        update(next);
        return next;
      },
      { replace: true },
    );

  return {
    isAddingAgent: params.has("add-agent"),
    editingAgent: params.get("agent"),
    readingAgentsMd: params.get("agents-md"),
    issuingFor: params.get("issue"),
    isAddingTrigger: params.has("add-trigger"),
    editingTrigger: params.get("trigger"),
    openNewAgent: () => change((next) => next.set("add-agent", "")),
    openAgentEdit: (name: string) => change((next) => next.set("agent", name)),
    openAgentsMd: (name: string) => change((next) => next.set("agents-md", name)),
    openTokenIssue: (name: string) => change((next) => next.set("issue", name)),
    openNewTrigger: () => change((next) => next.set("add-trigger", "")),
    closeAgentWindows: () => change(() => {}),
  };
}
