/**
 * AssistantRows: assistants as a tree of teams, in tall rows of a Ledger:
 * each lead by its glyph, and under it, joined by thin lines, the
 * assistants it leads, whose glyphs are its family. Each row says whether it's
 * running (its name washed in the accent, AssistantTag) and on what, what it's
 * for and its boards, and opens its page. A paused one fades.
 *
 * `brief` keeps only the tree and what each is doing, for the team on one
 * assistant's own page, where that assistant (`current`) is in full ink and
 * goes nowhere. Otherwise an active one's "now" ends with "start a run",
 * which opens the run window here (`onStartRun`) without opening its page.
 *
 * `limit` shows only the first rows, never cutting a team in two.
 *
 * Used by AssistantManager and AssistantDetail. The order is assistantTeams.ts;
 * the lines are .team-line in styles/assistants.css.
 */

import type { CSSProperties } from "react";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { assistantNow, describePhase } from "../entries/assistantNow";
import { AssistantTag } from "../entries/AssistantTag";
import { RunStateMark } from "../entries/RunStateMark";
import { arrangeTeams, cutBetweenTeams, type TeamPlace } from "./assistantTeams";

const COLUMNS = [
  { label: "assistant", span: 4 },
  { label: "now", span: 3 },
  { label: "what it's for", span: 3 },
  { label: "boards", span: 2 },
];
const BRIEF_COLUMNS = [
  { label: "assistant", span: 6 },
  { label: "now", span: 6 },
];

interface Props {
  /** The ones to show. */
  shown: Assistant[];
  /** Every assistant, for the glyphs' families. */
  assistants: Assistant[];
  runs: Run[];
  brief?: boolean;
  current?: Assistant;
  /** At most about this many rows (a team is never cut). */
  limit?: number;
  /** Opens the window that starts a run for this assistant. */
  onStartRun?: (name: string) => void;
}

export function AssistantRows({ shown, assistants, runs, brief = false, current, limit = Infinity, onStartRun }: Props) {
  return (
    <Ledger columns={brief ? BRIEF_COLUMNS : COLUMNS}>
      {cutBetweenTeams(arrangeTeams(shown), limit).map((place) => {
        const { assistant } = place;
        const now = assistantNow(assistant, runs);
        const cells = [
          <span className="team-place">
            <TeamLines place={place} />
            <AssistantTag assistant={assistant} assistants={assistants} runs={runs} large>
              {describeRole(place)}
            </AssistantTag>
          </span>,
          <>
            <RunStateMark phase={now.phase}>{describePhase(now)}</RunStateMark>
            {now.line && <span className={`cell-lines ledger-note${now.going ? "" : " quiet"}`}>{now.line}</span>}
            {onStartRun && assistant.active && (
              <button type="button" className="square quiet" onClick={() => onStartRun(assistant.name)}>
                start a run
              </button>
            )}
          </>,
        ];
        if (!brief)
          cells.push(
            <span className="cell-lines quiet">{assistant.description}</span>,
            <span className="cell-lines quiet">{assistant.boards.join(", ") || "none yet"}</span>,
          );
        return (
          <LedgerRow
            key={assistant.id}
            tall
            to={assistant.id === current?.id ? undefined : `/studio/assistants/${assistant.id}`}
            label={`${assistant.name}'s page`}
            className={[place.depth > 0 && "is-in-team", !assistant.active && "is-faded"].filter(Boolean).join(" ")}
            style={{ "--depth": place.depth } as CSSProperties}
            cells={cells}
          />
        );
      })}
    </Ledger>
  );
}

/** Under its name: "leads 3", or who leads it when the tree can't show that. */
function describeRole({ assistant, depth, leading }: TeamPlace): string {
  if (assistant.lead) return leading ? `leads ${leading}` : "lead, no one yet";
  if (assistant.led_by && depth === 0) return `led by ${assistant.led_by}`;
  return "";
}

/** The lines that join a row to its lead's glyph above it and to its own team below. */
function TeamLines({ place: { depth, runsOn, leading } }: { place: TeamPlace }) {
  return (
    <span aria-hidden="true">
      {runsOn.map((more, step) => {
        const own = step === depth - 1;
        if (!own && !more) return null;
        const look = own ? (more ? "team-line is-branch" : "team-line is-branch is-last") : "team-line";
        return <span key={step} className={look} style={{ "--step": step } as CSSProperties} />;
      })}
      {leading > 0 && <span className="team-line is-below" style={{ "--step": depth } as CSSProperties} />}
    </span>
  );
}
