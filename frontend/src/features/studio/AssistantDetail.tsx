/**
 * AssistantDetail ( /studio/assistants/<id> ): one assistant on one page,
 * under its name (StudioPage sets the name as the intro). The control band
 * holds what the owner does with it now: start a run (on the launcher, or by
 * hand with a token) and pause or resume it. Under it, its frames a square
 * apart, every one shown and changed in place:
 *
 *   setup      (the narrow column) everything it's set up with: what it's
 *              for, boards, skills, add-ons, lead, triggers; and "remove"
 *              (AssistantSetup)
 *   team       who leads it and whom it leads, as a tree with what each is
 *              doing (AssistantRows), when it's on a team
 *   manifest   its standing job, the one long text (AssistantManifest)
 *   lessons    what it saved for its own later runs, when it has saved any
 *              (AssistantLessons)
 *   activity   what it's doing and has done: now, its latest runs and
 *              comments (AssistantActivity)
 *
 * Used by StudioPage, which loads the assistants, boards, add-ons and runs;
 * this loads the assistant's triggers and its own runs (useAssistantRuns:
 * the studio's list holds only the newest of everyone's). Looks: .assistant-layout in
 * styles/studio.css.
 */

import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { fetchTriggers, removeAssistant, updateAssistant } from "../../api/assistantsApi";
import { ControlBand } from "../../components/ControlBand";
import { LabelRow } from "../../components/LabelRow";
import { PageSection } from "../../components/PageSection";
import { WordChoice } from "../../components/WordChoice";
import type { Addon } from "../../types/addon";
import type { Assistant, Trigger } from "../../types/assistant";
import type { Board } from "../../types/entry";
import type { Run } from "../../types/run";
import { AssistantActivity } from "./AssistantActivity";
import { AssistantLessons } from "./AssistantLessons";
import { AssistantManifest } from "./AssistantManifest";
import { liveRunsOf } from "../entries/assistantNow";
import { AssistantRows } from "./AssistantRows";
import { AssistantSetup } from "./AssistantSetup";
import { teamOf } from "./assistantTeams";
import { AssistantWindows } from "./AssistantWindows";
import { useAssistantRuns } from "./useAssistantRuns";
import { useAssistantWindowParam } from "./useAssistantWindowParam";

interface Props {
  assistant: Assistant;
  assistants: Assistant[];
  boards: Board[];
  addons: Addon[];
  runs: Run[];
  onChanged: () => void;
}

export function AssistantDetail({ assistant, assistants, boards, addons, runs, onChanged }: Props) {
  const windows = useAssistantWindowParam();
  const navigate = useNavigate();
  const [triggers, setTriggers] = useState<Trigger[]>([]);
  const [message, setMessage] = useState("");
  const itsRuns = useAssistantRuns(assistant.name, runs, assistant.id) ?? [];
  const live = liveRunsOf(assistant, itsRuns);
  const team = teamOf(assistant, assistants);

  const loadTriggers = () => fetchTriggers(assistant.name).then(setTriggers).catch(() => setTriggers([]));
  useEffect(() => {
    loadTriggers();
  }, [assistant.name]);

  const act = (action: () => Promise<unknown>, then: () => void = onChanged) =>
    action()
      .then(() => setMessage(""))
      .then(then)
      .catch((error) => setMessage(error instanceof Error ? error.message : String(error)));

  const remove = () =>
    window.confirm(`Remove ${assistant.name}? Its tokens stop working; what it added and wrote stays.`) &&
    act(
      () => removeAssistant(assistant.name),
      () => {
        onChanged();
        navigate("/studio/assistants");
      },
    );

  return (
    <>
      <ControlBand
        label="Assistant"
        controls={
          <div className="browse-controls word-list">
            <button type="button" className="square is-primary" onClick={() => windows.openTokenIssue(assistant.name)} disabled={!assistant.active}>
              start a run
            </button>
            <WordChoice
              label={assistant.active ? "pause" : "resume"}
              active={!assistant.active}
              onPick={() => act(() => updateAssistant(assistant.name, { active: !assistant.active }))}
            />
            {message && <span>{message}</span>}
          </div>
        }
      />
      <LabelRow wide>
        <div className="assistant-layout">
          <AssistantSetup
            key={assistant.id}
            assistant={assistant}
            assistants={assistants}
            boards={boards}
            addons={addons}
            triggers={triggers}
            running={live.length > 0}
            onAddTrigger={windows.openNewTrigger}
            onRemove={remove}
            onChanged={onChanged}
          />
          <div className="assistant-main">
            {team.length > 1 && (
              <PageSection id="team" caption={`Team (${team.length})`}>
                <AssistantRows shown={team} assistants={assistants} runs={runs} brief current={assistant} />
              </PageSection>
            )}
            <AssistantManifest key={assistant.id} assistant={assistant} onChanged={onChanged} />
            {assistant.lessons.length > 0 && <AssistantLessons assistant={assistant} onChanged={onChanged} />}
            <AssistantActivity assistant={assistant} assistants={assistants} runs={itsRuns} live={live} />
          </div>
        </div>
      </LabelRow>
      <AssistantWindows
        assistants={assistants}
        boards={boards}
        addons={addons}
        onChanged={onChanged}
        pageAssistant={assistant}
        triggers={triggers}
        onTriggersChanged={loadTriggers}
      />
    </>
  );
}
