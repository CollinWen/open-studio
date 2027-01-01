/**
 * AssistantManager: the studio's "assistants". The control band holds a search
 * (name, id, status, what it's for, boards), rows or grid
 * (StudioViewChoice), "add assistant" and "assistants.yaml" (every assistant's setup as
 * one file to download, no tokens). Below, every assistant as a tree of teams
 * (AssistantRows: each lead over those it leads, with who's running and on
 * what) or, with ?view=grid, cards
 * (AssistantCard). Teams with a run going come first (in the order they
 * stood when the page opened or the search changed, useSteadyOrder, so
 * rows don't jump as runs start and end), and the list shows
 * ASSISTANTS_SHOWN at a time, with "more" under it, so hundreds of assistants
 * stay a short page; the search still looks through every one.
 * Each opens the assistant's own page (/studio/assistants/<id>,
 * AssistantDetail), where it's changed, paused, issued tokens and its runs and
 * comments are. A paused assistant fades.
 *
 * Adding an assistant opens AssistantForm in a window (?add-assistant, AssistantWindows).
 * Used by StudioPage, which loads the assistants, boards and add-ons.
 */

import { useState } from "react";
import { fetchAssistantsYaml } from "../../api/assistantsApi";
import { ControlBand } from "../../components/ControlBand";
import { Icon } from "../../components/Icon";
import { LabelRow } from "../../components/LabelRow";
import type { Addon } from "../../types/addon";
import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { assistantNow, describePhase } from "../entries/assistantNow";
import type { Board } from "../../types/entry";
import { SearchField } from "../../components/SearchField";
import { AssistantCard } from "./AssistantCard";
import { AssistantRows } from "./AssistantRows";
import { arrangeTeams, cutBetweenTeams, runningTeamsFirst } from "./assistantTeams";
import { matchesSearch } from "./matchesSearch";
import { StudioCards } from "./StudioCard";
import { AssistantWindows } from "./AssistantWindows";
import { downloadText } from "./downloadText";
import { StudioViewChoice, useStudioView } from "./StudioViewChoice";
import { useAssistantWindowParam } from "./useAssistantWindowParam";
import { useSteadyOrder } from "./useSteadyOrder";

interface Props {
  assistants: Assistant[];
  boards: Board[];
  addons: Addon[];
  runs: Run[];
  /** Whether the runs have arrived (`runs` is empty until then, and in a studio with none yet). */
  runsLoaded: boolean;
  query: string;
  onSearch: (words: string) => void;
  onChanged: () => void;
}

/** How many assistants the list shows before "more" (a team is never cut in two). */
const ASSISTANTS_SHOWN = 50;

export function AssistantManager({ assistants, boards, addons, runs, runsLoaded, query, onSearch, onChanged }: Props) {
  const windows = useAssistantWindowParam();
  const view = useStudioView();
  const [message, setMessage] = useState("");
  const [paging, setPaging] = useState({ query, limit: ASSISTANTS_SHOWN });
  const limit = paging.query === query ? paging.limit : ASSISTANTS_SHOWN;
  const matching = assistants.filter((assistant) => {
    const now = assistantNow(assistant, runs);
    return matchesSearch(
      query, assistant.name, assistant.id, describePhase(now), now.line, assistant.description, assistant.boards.join(" "), assistant.led_by,
    );
  });
  const ordered = useSteadyOrder(runningTeamsFirst(matching, runs), query, runsLoaded);
  const showing = view === "grid" ? Math.min(limit, ordered.length) : cutBetweenTeams(arrangeTeams(ordered), limit).length;

  const downloadYaml = () =>
    fetchAssistantsYaml()
      .then((text) => downloadText("assistants.yaml", text))
      .then(() => setMessage(""))
      .catch((error) => setMessage(error instanceof Error ? error.message : String(error)));

  return (
    <>
      <ControlBand
        label="Assistants"
        controls={
          <div className="browse-controls">
            <SearchField value={query} onSearch={onSearch} placeholder="names, boards, what they do" />
            <StudioViewChoice />
            <button type="button" className="square quiet" onClick={windows.openNewAssistant}>
              <Icon name="plus" /> add assistant
            </button>
            <button type="button" className="square quiet" onClick={downloadYaml}>
              assistants.yaml
            </button>
            {message && <span>{message}</span>}
          </div>
        }
      />
      <LabelRow wide>
        {ordered.length === 0 && <p className="quiet">{assistants.length ? "No assistant matches that." : "No assistants yet."}</p>}
        {view === "grid" && (
          <StudioCards>
            {ordered.slice(0, limit).map((assistant) => (
              <AssistantCard key={assistant.id} assistant={assistant} assistants={assistants} runs={runs} />
            ))}
          </StudioCards>
        )}
        {view === "rows" && ordered.length > 0 && (
          <AssistantRows shown={ordered} assistants={assistants} runs={runs} limit={limit} onStartRun={windows.openTokenIssue} />
        )}
        {showing < ordered.length && (
          <button type="button" className="quiet" onClick={() => setPaging({ query, limit: limit + ASSISTANTS_SHOWN })}>
            more
          </button>
        )}
      </LabelRow>
      <AssistantWindows assistants={assistants} boards={boards} addons={addons} onChanged={onChanged} />
    </>
  );
}
