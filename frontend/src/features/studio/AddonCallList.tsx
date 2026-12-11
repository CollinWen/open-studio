/**
 * AddonCallList: the record of add-on calls a run made through the studio's
 * door (or every run's calls to one add-on): one line each, newest first, with
 * when, which action, its arguments (in short; pointing shows them whole) and
 * what came of it: done, failed, refused, declined, or waiting on you. A
 * waiting call has "approve" (the studio runs it now, as its run) and
 * "decline" beside it. While `live`, the list is read again every little
 * while, so a new call waiting on you shows up.
 *
 * Used by RunDetail (one run's calls) and AddonManager (one add-on's).
 */

import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { answerAddonCall, fetchAddonCalls } from "../../api/addonsApi";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import { LoadingWord } from "../../components/LoadingWord";
import type { AddonCall } from "../../types/addon";
import { formatTimeAgo } from "../entries/formatTimeAgo";

/** How often a live list is read again, in milliseconds. */
const READ_AGAIN_MS = 15_000;
/** How much of a call's arguments shows in its line. */
const ARGUMENTS_SHOWN = 120;

interface Props {
  run?: string;
  addon?: string;
  /** Read it again now and then (a live run's page). */
  live?: boolean;
  /** Called with how many calls are waiting on the owner, whenever it's read. */
  onWaiting?: (count: number) => void;
}

export function AddonCallList({ run, addon, live = false, onWaiting }: Props) {
  const [calls, setCalls] = useState<AddonCall[] | null>(null);
  const [answering, setAnswering] = useState("");
  const [problem, setProblem] = useState("");

  const read = useCallback(
    () => fetchAddonCalls({ run, addon }).then(setCalls).catch((error) => setProblem(String(error))),
    [run, addon],
  );

  useEffect(() => {
    read();
    if (!live) return;
    const timer = setInterval(read, READ_AGAIN_MS);
    return () => clearInterval(timer);
  }, [read, live]);

  useEffect(() => {
    if (calls) onWaiting?.(calls.filter((call) => call.state === "waiting").length);
  }, [calls, onWaiting]);

  const answer = (call: AddonCall, approve: boolean) => {
    setAnswering(call.id);
    answerAddonCall(call.id, approve)
      .then((answered) => setCalls((all) => all?.map((one) => (one.id === answered.id ? answered : one)) ?? null))
      .catch((error) => setProblem(error instanceof Error ? error.message : String(error)))
      .finally(() => setAnswering(""));
  };

  if (problem) return <p className="quiet">{problem}</p>;
  if (!calls) return <LoadingWord>reading</LoadingWord>;
  if (calls.length === 0) return <p className="quiet">None.</p>;

  const columns = [
    { label: "when", span: 2 },
    { label: run ? "action" : "action · run", span: 3 },
    { label: "arguments", span: 4 },
    { label: "outcome", span: 3 },
  ];
  return (
    <Ledger columns={columns}>
      {calls.map((call) => (
        <LedgerRow
          key={call.id}
          className={call.state === "waiting" ? "is-waiting" : undefined}
          cells={[
            <span className="quiet">{formatTimeAgo(call.created_at)}</span>,
            <>
              {call.addon ? `${call.addon} · ${call.tool}` : call.tool}
              {!run && (
                <span className="ledger-note quiet">
                  <Link to={`/studio/runs/${call.run_id}`} className="is-underlined">
                    {call.assistant}'s run
                  </Link>
                </span>
              )}
            </>,
            <span className="quiet call-arguments" title={JSON.stringify(call.arguments, null, 2)}>
              {describeArguments(call.arguments)}
            </span>,
            call.state === "waiting" ? (
              answering === call.id ? (
                <LoadingWord>answering</LoadingWord>
              ) : (
                <span className="word-list">
                  <span className="call-waiting">waiting on you</span>
                  <button type="button" className="square" onClick={() => answer(call, true)}>
                    approve
                  </button>
                  <button type="button" className="square quiet" onClick={() => answer(call, false)}>
                    decline
                  </button>
                </span>
              )
            ) : (
              <span className={call.state === "done" ? undefined : "quiet"}>
                {describeOutcome(call)}
              </span>
            ),
          ]}
        />
      ))}
    </Ledger>
  );
}

/** "to: a@b.com · subject: Notes", cut to fit a line. */
function describeArguments(args: Record<string, unknown>): string {
  const text = Object.entries(args)
    .map(([name, value]) => `${name}: ${typeof value === "string" ? value : JSON.stringify(value)}`)
    .join(" · ");
  if (!text) return "none";
  return text.length > ARGUMENTS_SHOWN ? `${text.slice(0, ARGUMENTS_SHOWN)}…` : text;
}

/** What came of it, with why when it didn't go through, and when you answered. */
function describeOutcome(call: AddonCall): string {
  const answered = call.answered_at ? ` (you answered ${formatTimeAgo(call.answered_at)})` : "";
  if (call.state === "done") return `done${answered}`;
  return `${call.state}${call.reason ? `: ${call.reason}` : ""}${answered}`;
}
