/**
 * useAssistantWindowParam: which of the studio's assistant windows is open, read
 * from the URL, so each can be linked to: `?add-assistant`, `?assistant=<name>`
 * (change one), `?agents-md=<name>` (read the AGENTS.md its runs get),
 * `?issue=<name>` (start a run for it), `?add-trigger` (add a trigger to the
 * assistant whose page it is) and `?trigger=<id>` (change one of its triggers).
 * Opening and closing replaces the address instead of adding to the history.
 * A token, once issued, is never put in the URL.
 *
 * Used by AssistantWindows, and by AssistantManager and AssistantDetail to open them.
 */

import { useSearchParams } from "react-router-dom";

export function useAssistantWindowParam() {
  const [params, setParams] = useSearchParams();

  const change = (update: (next: URLSearchParams) => void) =>
    setParams(
      (current) => {
        const next = new URLSearchParams(current);
        next.delete("add-assistant");
        next.delete("assistant");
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
    isAddingAssistant: params.has("add-assistant"),
    editingAssistant: params.get("assistant"),
    readingAgentsMd: params.get("agents-md"),
    issuingFor: params.get("issue"),
    isAddingTrigger: params.has("add-trigger"),
    editingTrigger: params.get("trigger"),
    openNewAssistant: () => change((next) => next.set("add-assistant", "")),
    openAssistantEdit: (name: string) => change((next) => next.set("assistant", name)),
    openAgentsMd: (name: string) => change((next) => next.set("agents-md", name)),
    openTokenIssue: (name: string) => change((next) => next.set("issue", name)),
    openNewTrigger: () => change((next) => next.set("add-trigger", "")),
    closeAssistantWindows: () => change(() => {}),
  };
}
