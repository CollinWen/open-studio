/**
 * TriggerList: an assistant's triggers, what starts a run for it on its own,
 * one to a line, sized for its setup's narrow column: when, as a sentence
 * ("when mentioned by you", "Mon, Fri at 09:00 UTC"), and where (which of
 * its boards), then under it, small and quiet, how it should respond (the owner's
 * instructions) and when it last started a run. A trigger that's turned off
 * is quiet. Each links to its window (?trigger=<id>) to change it.
 *
 * Used by AssistantSetup ("triggers").
 */

import { Link } from "react-router-dom";
import type { Trigger } from "../../types/assistant";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { describeTriggerWhen, describeTriggerWhere } from "./describeTrigger";

interface Props {
  triggers: Trigger[];
  /** The address that opens one trigger's window. */
  linkTo: (id: string) => string;
}

export function TriggerList({ triggers, linkTo }: Props) {
  if (triggers.length === 0) {
    return <p className="fact-note">None: it runs only when you start it.</p>;
  }
  return (
    <div className="fact-lines">
      {triggers.map((trigger) => (
        <p key={trigger.id} className={trigger.active ? undefined : "quiet"}>
          <Link to={linkTo(trigger.id)}>
            {describeTriggerWhen(trigger)}, on {describeTriggerWhere(trigger)}
            {trigger.active ? "" : " (off)"}
          </Link>
          <span className="fact-note">
            {trigger.instructions || "its manifest decides how"} · last{" "}
            {trigger.last_fired_at ? formatTimeAgo(trigger.last_fired_at) : "never"}
          </span>
        </p>
      ))}
    </div>
  );
}
