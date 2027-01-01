/**
 * AssistantSetup: the "setup" frame of an assistant's page, the one place
 * where everything it's set up with is shown and changed, each change saved
 * at once: one line on what it's for (saved when you leave the field), the
 * boards it may add to, its skills (SkillPicker: the owner's and the ones
 * the studio chose from its setup), its add-ons with how it
 * should use each (AddonPicker; instructions saved when you leave them),
 * the model its runs use (AssistantModel), whether it leads others or who leads it (AssistantLead), and what starts a
 * run for it on its own (TriggerList, with a plus). Its id and when it was
 * last seen head the frame; "remove" ends it. Every part is a fact, a small
 * caption over its value, a line apart, as an entry's wall label is.
 *
 * Used by AssistantDetail, as the narrow column beside the manifest and the
 * activity. Its manifest is edited in its own frame (AssistantManifest).
 */

import { useState } from "react";
import { chooseSkillsAgain, updateAssistant, type AssistantSettings, type ModelPick, type SkillsLeftOut } from "../../api/assistantsApi";
import { PageSection } from "../../components/PageSection";
import { Icon } from "../../components/Icon";
import { WordChoice } from "../../components/WordChoice";
import type { Addon } from "../../types/addon";
import type { Assistant, Trigger } from "../../types/assistant";
import type { Board } from "../../types/entry";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { HOME_BOARD } from "../grid/boardPath";
import { AddonPicker } from "./AddonPicker";
import { AssistantLead } from "./AssistantLead";
import { AssistantModel } from "./AssistantModel";
import { SkillPicker } from "./SkillPicker";
import { TriggerList } from "./TriggerList";

interface Props {
  assistant: Assistant;
  assistants: Assistant[];
  boards: Board[];
  addons: Addon[];
  triggers: Trigger[];
  /** Whether any of its runs is working now: then a note says what a change reaches. */
  running: boolean;
  onAddTrigger: () => void;
  onRemove: () => void;
  onChanged: () => void;
}

export function AssistantSetup({ assistant, assistants, boards, addons, triggers, running, onAddTrigger, onRemove, onChanged }: Props) {
  const [description, setDescription] = useState(assistant.description);
  const [instructions, setInstructions] = useState(assistant.addon_instructions);
  const [problem, setProblem] = useState("");

  const report = (error: unknown) => setProblem(error instanceof Error ? error.message : String(error));
  const save = (changes: Partial<AssistantSettings & SkillsLeftOut & ModelPick>) =>
    updateAssistant(assistant.name, changes)
      .then(() => setProblem(""))
      .then(onChanged)
      .catch(report);

  const toggled = (list: string[], one: string) => (list.includes(one) ? list.filter((item) => item !== one) : [...list, one]);
  const instructionsFor = (picked: string[]) =>
    Object.fromEntries(picked.map((one) => [one, (instructions[one] ?? "").trim()]));
  const saveDescription = () => description.trim() !== assistant.description && save({ description: description.trim() });

  return (
    <PageSection id="setup" caption="Setup">
      <div className="setup-facts">
        <p className="fact-note">
          id {assistant.id} · last seen {assistant.last_seen_at ? formatTimeAgo(assistant.last_seen_at) : "never"}
        </p>
        <label className="fact">
          <span className="fact-caption">what it's for</span>
          <input
            placeholder="in one line"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            onBlur={saveDescription}
            onKeyDown={(event) => event.key === "Enter" && event.currentTarget.blur()}
          />
        </label>
        <div className="fact">
          <span className="fact-caption">boards it may add to</span>
          <p className="word-list is-ovals" role="group" aria-label="boards it may add to">
            {boards
              .filter((board) => board.slug !== HOME_BOARD)
              .map((board) => (
                <WordChoice
                  key={board.slug}
                  label={board.slug}
                  look="oval"
                  active={assistant.boards.includes(board.slug)}
                  onPick={() => save({ boards: toggled(assistant.boards, board.slug) })}
                />
              ))}
          </p>
        </div>
        <SkillPicker
          picked={assistant.skills}
          onChange={(skills) => save({ skills })}
          assistant={assistant}
          onLeaveOut={(skills_left_out) => save({ skills_left_out })}
          onChooseAgain={() => chooseSkillsAgain(assistant.name).then(onChanged).catch(report)}
          onCheckBack={onChanged}
        />
        <AddonPicker
          assistant={assistant.name}
          addons={addons}
          picked={assistant.addons}
          instructions={instructions}
          onPick={(picked) => {
            const kept = picked.filter((one) => addons.some((addon) => addon.name === one));
            save({ addons: kept, addon_instructions: instructionsFor(kept) });
          }}
          onInstruct={setInstructions}
          onInstructed={() => save({ addon_instructions: instructionsFor(assistant.addons) })}
        />
        <AssistantModel model={assistant.model} onSave={(model) => save({ model })} />
        <AssistantLead assistant={assistant} assistants={assistants} onChanged={onChanged} />
        <div className="fact">
          <span className="fact-caption word-list">
            triggers
            <button type="button" className="square" onClick={onAddTrigger} aria-label="add a trigger">
              <Icon name="plus" />
            </button>
          </span>
          <TriggerList triggers={triggers} linkTo={(id) => `?trigger=${id}`} />
        </div>
        {running && (
          <p className="fact-note">
            A change reaches the runs started after it. Pausing it, or taking a board away, stops what running ones
            can do at once.
          </p>
        )}
        {problem && <p className="fact-note">{problem}</p>}
        <p className="word-list">
          <button type="button" className="square quiet" onClick={onRemove}>
            remove {assistant.name}
          </button>
        </p>
      </div>
    </PageSection>
  );
}
