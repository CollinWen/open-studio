/**
 * AddonActionPicks: what one assistant may do with one add-on that runs
 * through the studio (the studio's own search and read, or a Composio
 * service): each action with its pick, "on" (runs at once), "ask" (waits for
 * the owner on the run's page) or "off" (refused, and never shown to its
 * runs). Every action starts off. A short list shows whole; a long one (a
 * Composio toolkit's) shows the picked actions, and a search finds the rest.
 * Each pick saves at once (`onPick`).
 *
 * Used by AddonPicker, under each studio or Composio add-on the assistant has.
 * The actions come from the add-on's catalog (addonsApi.ts).
 */

import { useEffect, useState } from "react";
import { fetchAddonCatalog } from "../../api/addonsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { SearchField } from "../../components/SearchField";
import { WordChoice } from "../../components/WordChoice";
import type { ActionPick, Addon, CatalogTool } from "../../types/addon";
import { describeActionHint } from "./describeActionHint";
import { matchesSearch } from "./matchesSearch";

const PICKS: ActionPick[] = ["on", "ask", "off"];
/** Up to this many actions show whole; past it, the picked ones and a search. */
const SHOWN_WHOLE = 8;
/** The most unpicked actions a search shows at once. */
const FOUND_MAX = 12;

interface Props {
  addon: Addon;
  /** This assistant's picks for this add-on; an action not named is off. */
  picks: Record<string, "on" | "ask">;
  onPick: (tool: string, pick: ActionPick) => void;
}

export function AddonActionPicks({ addon, picks, onPick }: Props) {
  const [actions, setActions] = useState<CatalogTool[] | null>(null);
  const [problem, setProblem] = useState("");
  const [words, setWords] = useState("");

  useEffect(() => {
    fetchAddonCatalog(addon.name)
      .then((found) => (setActions(found), setProblem("")))
      .catch((error) => setProblem(error instanceof Error ? error.message : String(error)));
  }, [addon.name]);

  if (problem) return <p className="fact-note">Its actions couldn't be read: {problem}</p>;
  if (!actions) return <LoadingWord>reading its actions</LoadingWord>;

  const whole = actions.length <= SHOWN_WHOLE;
  // Picks for actions the catalog no longer lists still show, so they can be turned off.
  const missing = Object.keys(picks)
    .filter((tool) => !actions.some((action) => action.tool === tool))
    .map((tool) => ({ tool, name: "", description: "", tags: [] }));
  const picked = [...actions.filter((action) => picks[action.tool]), ...missing];
  const found = words
    ? actions.filter((action) => !picks[action.tool] && matchesSearch(words, action.tool, action.name, action.description)).slice(0, FOUND_MAX)
    : [];
  const shown = whole ? [...actions, ...missing] : [...picked, ...found];

  return (
    <div className="action-picks">
      {shown.map((action) => (
        <div key={action.tool} className="action-pick">
          <span className="action-pick-name" title={action.description}>
            {action.name || action.tool}
            <span className="fact-note">
              {[action.name && action.tool, describeActionHint(action.tags)].filter(Boolean).join(" · ")}
            </span>
          </span>
          <span className="word-list" role="group" aria-label={`${action.tool}: on, ask or off`}>
            {PICKS.map((pick) => (
              <WordChoice
                key={pick}
                label={pick}
                active={(picks[action.tool] ?? "off") === pick}
                onPick={() => onPick(action.tool, pick)}
              />
            ))}
          </span>
        </div>
      ))}
      {!whole && (
        <p className="fact-note word-list">
          <span>{picked.length === 0 ? `all ${actions.length} actions off;` : `${actions.length - picked.length} more off;`}</span>
          <SearchField value={words} onSearch={setWords} placeholder="find an action to pick" />
        </p>
      )}
    </div>
  );
}
