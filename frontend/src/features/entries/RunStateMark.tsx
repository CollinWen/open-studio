/**
 * RunStateMark: a run's (or an assistant's) phase as a small square and its
 * word: a filled accent square breathing slowly while it's running, an
 * outlined one while it's starting, ink for one that ended badly, and faint
 * for everything at rest. The word always says it too, so the color never
 * has to.
 *
 * Used by the runs lists and pages, the assistants list and AssistantPeek.
 * Looks: .run-state in styles/assistants.css.
 */

import type { AssistantNow } from "./assistantNow";

interface Props {
  phase: AssistantNow["phase"];
  /** Words to show in place of the phase's own ("running ×2"). */
  children?: string;
}

const LOOKS: Partial<Record<Props["phase"], string>> = {
  running: "is-running",
  starting: "is-starting",
  "stopped early": "is-wrong",
  "didn't start": "is-wrong",
};

export function RunStateMark({ phase, children }: Props) {
  return (
    <span className={`run-state ${LOOKS[phase] ?? "is-resting"}`}>
      <span className="run-state-square" aria-hidden="true" />
      {children ?? phase}
    </span>
  );
}
