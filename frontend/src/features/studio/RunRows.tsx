/**
 * RunRows: runs in tall rows of a Ledger, one thing to a column, in the
 * order you'd ask: whose it is (its glyph and name, when and by whom it was
 * started), how it stands (its phase, since when, how long), what it's doing
 * now or said when it finished, and what it made, with links to its log and to
 * its harness's own session. The row opens the run's page. With `ofOne`, the
 * runs are all one assistant's, so its name gives way to when each started.
 *
 * Used by RunList.
 */

import { Link } from "react-router-dom";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { AssistantTag } from "../entries/AssistantTag";
import { describeRunLength, describeRunMoment, isLive, runPhase } from "../entries/runPhase";
import { RunStateMark } from "../entries/RunStateMark";
import { describeRunWork } from "./describeRunWork";
import { describeStarter } from "./describeStarter";
import { formatMoment, formatRunName } from "./formatRunName";

const COLUMNS = [
  { label: "run", span: 3 },
  { label: "state", span: 2 },
  { label: "doing now, or what it did", span: 5 },
  { label: "made", span: 2 },
];

interface Props {
  runs: Run[];
  assistants: Assistant[];
  /** Every run known, for the card that says what an assistant is doing now. */
  allRuns: Run[];
  ofOne?: boolean;
}

export function RunRows({ runs, assistants, allRuns, ofOne = false }: Props) {
  return (
    <Ledger columns={COLUMNS}>
      {runs.map((run) => {
        const assistant = assistants.find((one) => one.id === run.assistant_id);
        const started = `${formatMoment(run.created_at)}, by ${describeStarter(run)}`;
        return (
          <LedgerRow
            key={run.id}
            tall
            to={`/studio/runs/${run.id}`}
            label={`the run ${formatRunName(run)}`}
            cells={[
              ofOne ? (
                <>
                  <span className="ledger-note">{formatMoment(run.created_at)}</span>
                  <span className="ledger-note quiet">by {describeStarter(run)}</span>
                </>
              ) : assistant ? (
                <AssistantTag assistant={assistant} assistants={assistants} runs={allRuns} running={runPhase(run) === "running"} large>
                  {started}
                </AssistantTag>
              ) : (
                <>
                  <span className="ledger-note">{run.assistant}</span>
                  <span className="ledger-note quiet">{started}</span>
                </>
              ),
              <>
                <RunStateMark phase={runPhase(run)} />
                <span className="ledger-note run-fact quiet">{describeRunMoment(run)}</span>
                <span className="ledger-note run-fact quiet">{describeRunLength(run)}</span>
              </>,
              <RunWords run={run} />,
              <>
                {describeRunWork(run).map((line) => (
                  <span key={line} className="ledger-note run-fact quiet">
                    {line}
                  </span>
                ))}
                {(run.logged_at || run.session_url) && (
                  <span className="ledger-note run-fact word-list">
                    {run.logged_at && <Link to={`/studio/runs/${run.id}#log`}>log</Link>}
                    {run.session_url && (
                      <a href={run.session_url} target="_blank" rel="noreferrer">
                        session
                      </a>
                    )}
                  </span>
                )}
              </>,
            ]}
          />
        );
      })}
    </Ledger>
  );
}

/** What it said when it finished, or says it's doing now; what it was asked, when it has said nothing. */
function RunWords({ run }: { run: Run }) {
  const words = run.summary || (runPhase(run) === "didn't start" ? run.launched_on.replace(/^failed: /, "") : run.status);
  if (words) return <span className="cell-lines">{words}</span>;
  if (run.task) return <span className="cell-lines quiet">asked: {run.task}</span>;
  return <span className="quiet">{isLive(run) ? "no status yet" : "left no summary"}</span>;
}
