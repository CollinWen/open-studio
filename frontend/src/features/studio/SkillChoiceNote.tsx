/**
 * SkillChoiceNote: the quiet lines under an assistant's skills that say what
 * the studio chose for it: how many skills and when, or that it's choosing
 * now (reading the assistant again every few seconds until it's done), with
 * "choose again"; then the skills the owner left out of the choice, each a
 * word that gives it back.
 *
 * Used by SkillPicker on an assistant's page. The choice itself is made on the
 * backend (assistants/skill_choice.py), after each change to the assistant's setup.
 */

import { useEffect } from "react";
import { LoadingWord } from "../../components/LoadingWord";
import type { Assistant } from "../../types/assistant";
import { formatTimeAgo } from "../entries/formatTimeAgo";

// While a choice is under way, how often its page asks whether it's done.
const CHECK_AGAIN_MS = 4000;

interface Props {
  assistant: Assistant;
  /** Saves the skills left out, all at once. */
  onGiveBack?: (leftOut: string[]) => void;
  /** Asks for a new choice now. */
  onChooseAgain?: () => void;
  /** Reads the assistant again, while a choice is under way. */
  onCheckBack?: () => void;
}

export function SkillChoiceNote({
  assistant,
  onGiveBack,
  onChooseAgain,
  onCheckBack,
}: Props) {
  const {
    chosen_skills: chosen,
    skills_left_out: leftOut,
    skills_choosing: choosing,
  } = assistant;

  useEffect(() => {
    if (!choosing || !onCheckBack) return;
    const timer = window.setTimeout(onCheckBack, CHECK_AGAIN_MS);
    return () => window.clearTimeout(timer);
  }, [assistant, choosing, onCheckBack]);

  const said = assistant.skills_chosen_at
    ? `The studio chose ${chosen.length} from its setup, ${formatTimeAgo(assistant.skills_chosen_at)}.`
    : "The studio hasn't chosen any for it yet.";

  return (
    <>
      <p className="fact-note">
        <span className="word-list">
          {choosing ? <LoadingWord>choosing</LoadingWord> : <span>{said}</span>}
          {!choosing && onChooseAgain && (
            <button
              type="button"
              className="square quiet"
              onClick={onChooseAgain}
            >
              choose again
            </button>
          )}
        </span>
      </p>
      {leftOut.length > 0 && (
        <p className="fact-note">
          <span className="word-list">
            <span>Left out:</span>
            {leftOut.map((name) => (
              <button
                key={name}
                type="button"
                className="square quiet"
                title="Give it back: the studio may choose it again"
                onClick={() =>
                  onGiveBack?.(leftOut.filter((one) => one !== name))
                }
              >
                {name}
              </button>
            ))}
          </span>
        </p>
      )}
    </>
  );
}
