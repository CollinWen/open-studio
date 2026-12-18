/**
 * AssistantForm: add an assistant, in plain fields: its name (it can't
 * change later), one line on what it's for, its
 * manifest (its standing job, written into every run's prompt, in a
 * TextEditor; a starting outline is offered while it's empty), the boards it
 * may add to, any skills it must have, found in the assistant resources
 * (SkillPicker; the studio chooses the rest once it's added), and the add-ons it uses, each with the owner's instructions
 * for it (AddonPicker). Boards, skills and add-ons are ovals, filled when
 * on. The last line holds "add", a solid ink square, and "cancel".
 *
 * Used by AssistantManager, in a PaperWindow (AssistantWindows). Once added,
 * all of it is changed in place on the assistant's page (AssistantSetup,
 * AssistantManifest), where its triggers are added too. Tokens are issued
 * separately (TokenForm); an assistant has none of its own.
 */

import { useState } from "react";
import { addAssistant } from "../../api/assistantsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { TextEditor } from "../../components/TextEditor";
import { WordChoice } from "../../components/WordChoice";
import type { Addon } from "../../types/addon";
import type { Board } from "../../types/entry";
import { HOME_BOARD } from "../grid/boardPath";
import { AddonPicker } from "./AddonPicker";
import { SkillPicker } from "./SkillPicker";

interface Props {
  boards: Board[];
  addons: Addon[];
  onSaved: () => void;
  onCancel: () => void;
}

const SAVING = "saving";

/** Shown in an empty manifest: the outline a manifest follows (also on an assistant's page). */
export const MANIFEST_OUTLINE = [
  "its manifest, the job every run starts from:",
  "Objective: what it is ultimately for.",
  "Focus: what it works on, and what it leaves alone.",
  "Tools: which it uses for what (the studio first, then its add-ons).",
  "Hand back: what it adds and logs, and how much.",
].join("\n");

export function AssistantForm({ boards, addons, onSaved, onCancel }: Props) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [manifest, setManifest] = useState("");
  const [onBoards, setOnBoards] = useState<string[]>([]);
  const [skills, setSkills] = useState<string[]>([]);
  const [picked, setPicked] = useState<string[]>([]);
  const [instructions, setInstructions] = useState<Record<string, string>>({});
  const [status, setStatus] = useState("");

  const toggleBoard = (slug: string) =>
    setOnBoards(onBoards.includes(slug) ? onBoards.filter((one) => one !== slug) : [...onBoards, slug]);

  const save = () => {
    const kept = picked.filter((one) => addons.some((addon) => addon.name === one));
    const settings = {
      description: description.trim(),
      manifest: manifest.trim(),
      boards: onBoards,
      skills,
      addons: kept,
      addon_instructions: Object.fromEntries(kept.map((one) => [one, (instructions[one] ?? "").trim()])),
    };
    setStatus(SAVING);
    addAssistant({ name: name.trim().toLowerCase(), ...settings }).then(onSaved).catch((error) => setStatus(error instanceof Error ? error.message : String(error)));
  };

  return (
    <form className="studio-form" onSubmit={(event) => (event.preventDefault(), save())}>
      <input placeholder="name (lowercase, used in links)" value={name} onChange={(e) => setName(e.target.value)} />
      <input placeholder="what it's for, in one line" value={description} onChange={(e) => setDescription(e.target.value)} />
      <TextEditor
        rows={7}
        placeholder={MANIFEST_OUTLINE}
        label="manifest"
        value={manifest}
        onChange={setManifest}
      />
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
                active={onBoards.includes(board.slug)}
                onPick={() => toggleBoard(board.slug)}
              />
            ))}
        </p>
      </div>
      <SkillPicker picked={skills} onChange={setSkills} />
      <AddonPicker
        assistant={name.trim().toLowerCase()}
        addons={addons}
        picked={picked}
        instructions={instructions}
        onPick={setPicked}
        onInstruct={setInstructions}
      />
      <p className="word-list studio-form-actions">
        <button type="submit" className="square is-primary" disabled={status === SAVING || !name.trim()}>
          add
        </button>
        <button type="button" className="square quiet" onClick={onCancel}>
          cancel
        </button>
        {status === SAVING ? <LoadingWord>{status}</LoadingWord> : <span className="quiet">{status}</span>}
      </p>
    </form>
  );
}
