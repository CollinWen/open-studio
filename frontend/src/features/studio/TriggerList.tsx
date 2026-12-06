/**
 * TriggerList: an assistant's triggers, what starts a run for it on its own, as
 * a Ledger: when (a sentence: "when mentioned by you", "Mon, Fri at 09:00
 * UTC"), where (which of its boards), how it should respond (the owner's
 * instructions, or a quiet "no instructions"), and when it last started a
 * run. A trigger that's turned off fades. Each row links to its window
 * (?trigger=<id>) to change it.
 *
 * Used by AssistantDetail ("triggers").
 */

import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import type { Trigger } from "../../types/assistant";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { describeTriggerWhen, describeTriggerWhere } from "./describeTrigger";

const COLUMNS = [
  { label: "starts a run", span: 3 },
  { label: "on", span: 2 },
  { label: "how it responds", span: 5 },
  { label: "last", span: 2 },
];

interface Props {
  triggers: Trigger[];
  /** The address that opens one trigger's window. */
  linkTo: (id: string) => string;
}

export function TriggerList({ triggers, linkTo }: Props) {
  if (triggers.length === 0) {
    return <p className="quiet">No triggers: it runs only when you start it.</p>;
  }
  return (
    <Ledger columns={COLUMNS}>
      {triggers.map((trigger) => (
        <LedgerRow
          key={trigger.id}
          to={linkTo(trigger.id)}
          className={trigger.active ? undefined : "is-faded"}
          cells={[
            <>
              {describeTriggerWhen(trigger)}
              {!trigger.active && <span className="quiet"> (off)</span>}
            </>,
            <span className="quiet">{describeTriggerWhere(trigger)}</span>,
            trigger.instructions || <span className="quiet">no instructions: its manifest decides</span>,
            <span className="quiet">{trigger.last_fired_at ? formatTimeAgo(trigger.last_fired_at) : "never"}</span>,
          ]}
        />
      ))}
    </Ledger>
  );
}
