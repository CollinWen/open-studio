/**
 * AddonPicker: the add-on part of an assistant's setup. Every add-on is an
 * oval, filled when the assistant has it; pointing at one says what it is.
 * Under them, for each add-on it has, a TextEditor for the owner's
 * instructions: how this assistant should use it ("draft replies; never send").
 * They go into its runs' AGENTS.md, under that add-on's guide. An add-on it still has
 * that was since removed from the studio is named in a quiet line: the
 * next save drops it.
 *
 * Used by AssistantForm (adding one) and AssistantSetup (its page, where
 * `onInstructed` saves the instructions when you leave them). Add-ons themselves are defined, and their guides
 * written, on the studio's add-ons page (AddonManager).
 */

import { TextEditor } from "../../components/TextEditor";
import { WordChoice } from "../../components/WordChoice";
import type { Addon } from "../../types/addon";
import { summarizeAddon } from "./addonSummary";

interface Props {
  /** The assistant's name, or "" while it's being added. */
  assistant: string;
  addons: Addon[];
  picked: string[];
  instructions: Record<string, string>;
  onPick: (picked: string[]) => void;
  onInstruct: (instructions: Record<string, string>) => void;
  /** Called when focus leaves an add-on's instructions. */
  onInstructed?: () => void;
}

export function AddonPicker({ assistant, addons, picked, instructions, onPick, onInstruct, onInstructed }: Props) {
  const known = addons.filter((addon) => picked.includes(addon.name));
  const gone = picked.filter((name) => !addons.some((addon) => addon.name === name));
  const toggle = (name: string) => onPick(picked.includes(name) ? picked.filter((one) => one !== name) : [...picked, name]);

  return (
    <>
      <p className="word-list is-ovals" role="group" aria-label="add-ons">
        <span className="quiet">add-ons</span>
        {addons.map((addon) => (
          <WordChoice
            key={addon.name}
            label={addon.name}
            look="oval"
            hint={summarizeAddon(addon.guide)}
            active={picked.includes(addon.name)}
            onPick={() => toggle(addon.name)}
          />
        ))}
      </p>
      {gone.length > 0 && (
        <p className="quiet">Removed from the studio since, and dropped at the next save: {gone.join(", ")}.</p>
      )}
      {known.map((addon) => (
        <div key={addon.name} className="addon-instructions">
          <span className="quiet">
            {addon.name}: how {assistant || "this assistant"} should use it
          </span>
          <TextEditor
            rows={2}
            label={`how ${assistant || "this assistant"} should use ${addon.name}`}
            placeholder="optional: what to do with it, or never do (its guide says what it is)"
            value={instructions[addon.name] ?? ""}
            onChange={(text) => onInstruct({ ...instructions, [addon.name]: text })}
            onBlur={onInstructed}
          />
        </div>
      ))}
    </>
  );
}
