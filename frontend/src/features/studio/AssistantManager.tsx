/**
 * AssistantManager: the studio's "assistants". The control band holds a search
 * (name, id, status, what it's for, boards), rows or grid
 * (StudioViewChoice), "add assistant" and "assistants.yaml" (every assistant's setup as
 * one file to download, no tokens). Below, every assistant, as rows of a Ledger
 * (its glyph, name and id, marked "lead" or "led by" whom, with what it's for, what it's doing now, the boards it's
 * signed on to, when it was last seen) or, with ?view=grid, cards
 * (AssistantCard). Each opens the assistant's own page (/studio/assistants/<id>,
 * AssistantDetail), where it's changed, paused, issued tokens and its runs and
 * comments are. A paused assistant fades. In the rows, each active assistant
 * has "start a run" at the row's far end, which opens the start-a-run window
 * right here (?issue=<name>, AssistantWindows) without opening its page.
 *
 * Adding an assistant opens AssistantForm in a window (?add-assistant, AssistantWindows).
 * Used by StudioPage, which loads the assistants, boards and add-ons.
 */

import { useState } from "react";
import { fetchAssistantsYaml } from "../../api/assistantsApi";
import { ControlBand } from "../../components/ControlBand";
import { Icon } from "../../components/Icon";
import { LabelRow } from "../../components/LabelRow";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import type { Addon } from "../../types/addon";
import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { describeAssistantNow } from "./describeAssistantNow";
import type { Board } from "../../types/entry";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { SearchField } from "../../components/SearchField";
import { AssistantGlyph } from "../glyphs/AssistantGlyph";
import { AssistantCard } from "./AssistantCard";
import { matchesSearch } from "./matchesSearch";
import { StudioCards } from "./StudioCard";
import { AssistantWindows } from "./AssistantWindows";
import { downloadText } from "./downloadText";
import { StudioViewChoice, useStudioView } from "./StudioViewChoice";
import { useAssistantWindowParam } from "./useAssistantWindowParam";

interface Props {
  assistants: Assistant[];
  boards: Board[];
  addons: Addon[];
  runs: Run[];
  query: string;
  onSearch: (words: string) => void;
  onChanged: () => void;
}

const COLUMNS = [
  { label: "assistant", span: 3 },
  { label: "doing now", span: 4 },
  { label: "boards", span: 2 },
  { label: "last seen", span: 2 },
  // Left empty: each row's "start a run" sits over it (LedgerRow's action).
  { label: "", span: 1 },
];

export function AssistantManager({ assistants, boards, addons, runs, query, onSearch, onChanged }: Props) {
  const windows = useAssistantWindowParam();
  const view = useStudioView();
  const [message, setMessage] = useState("");
  const shown = assistants.filter((assistant) =>
    matchesSearch(query, assistant.name, assistant.id, describeAssistantNow(assistant, runs), assistant.description, assistant.boards.join(" ")),
  );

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
        {shown.length === 0 && <p className="quiet">{assistants.length ? "No assistant matches that." : "No assistants yet."}</p>}
        {view === "grid" && (
          <StudioCards>
            {shown.map((assistant) => (
              <AssistantCard key={assistant.id} assistant={assistant} assistants={assistants} runs={runs} />
            ))}
          </StudioCards>
        )}
        {view === "rows" && shown.length > 0 && (
          <Ledger columns={COLUMNS}>
            {shown.map((assistant) => (
              <LedgerRow
                key={assistant.id}
                to={`/studio/assistants/${assistant.id}`}
                className={assistant.active ? undefined : "is-faded"}
                cells={[
                  <>
                    <AssistantGlyph assistant={assistant} assistants={assistants} pixels={20} className="is-inline" />
                    {assistant.name} <span className="quiet">{assistant.id}</span>
                    {assistant.lead && <span className="entry-mark"> lead</span>}
                    {assistant.led_by && <span className="quiet"> · led by {assistant.led_by}</span>}
                  </>,
                  describeAssistantNow(assistant, runs),
                  <span className="quiet">{assistant.boards.join(", ") || "none yet"}</span>,
                  <span className="quiet">{assistant.last_seen_at ? formatTimeAgo(assistant.last_seen_at) : "never seen"}</span>,
                  null,
                ]}
                action={
                  assistant.active && (
                    <button type="button" className="square quiet" onClick={() => windows.openTokenIssue(assistant.name)}>
                      start a run
                    </button>
                  )
                }
              />
            ))}
          </Ledger>
        )}
      </LabelRow>
      <AssistantWindows assistants={assistants} boards={boards} addons={addons} onChanged={onChanged} />
    </>
  );
}
