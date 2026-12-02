/**
 * RunList: the studio's "runs": every token issued, since each is a run (one
 * session), newest first. Each is named by its agent and when it started
 * (formatRunName), not its id: rows of a Ledger (the run, its summary, what
 * it did, counted, and its state), or with ?view=grid framed cards
 * (RunCard). Every run opens its own page (/studio/runs/<id>, RunDetail),
 * with its plans, comments, entries and session link. A run that ran out
 * without finishing is faded.
 *
 * Used by StudioPage, which loads the runs and narrows them to one agent on
 * ?agent= (shown as a filled oval; clicking it shows every run again), and
 * by AgentDetail for an agent's latest runs (`compact`: rows only, no band).
 * Tokens are issued from an agent's page (AgentDetail), not here.
 */

import { useSearchParams } from "react-router-dom";
import { ControlBand } from "../../components/ControlBand";
import { LabelRow } from "../../components/LabelRow";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import { WordChoice } from "../../components/WordChoice";
import type { Run } from "../../types/run";
import { describeRunState, describeRunWork } from "./describeRunState";
import { formatMoment } from "./formatRunName";
import { RunCard } from "./RunCard";
import { StudioViewChoice, useStudioView } from "./StudioViewChoice";

const COLUMNS = [
  { label: "run", span: 3 },
  { label: "summary", span: 5 },
  { label: "what it did", span: 2 },
  { label: "state", span: 2 },
];

interface Props {
  runs: Run[];
  /** Set when the list is narrowed to one agent's runs. */
  agent?: string;
  /** Rows only, without the control band: an agent's latest runs on its page. */
  compact?: boolean;
}

export function RunList({ runs, agent, compact = false }: Props) {
  const view = useStudioView();
  const [, setParams] = useSearchParams();

  const list =
    runs.length === 0 ? (
      <p className="quiet">No runs yet. Issue a token from an agent's page to start one.</p>
    ) : view === "grid" && !compact ? (
      <div className="entry-grid studio-cards">
        {runs.map((run) => (
          <RunCard key={run.id} run={run} />
        ))}
      </div>
    ) : (
      <RunRows runs={runs} />
    );

  if (compact) return list;
  return (
    <>
      <ControlBand
        label="Runs"
        controls={
          <div className="browse-controls">
            <StudioViewChoice />
            {agent && (
              <span className="word-list is-ovals">
                <WordChoice label={`${agent}'s runs`} look="oval" active onPick={() => setParams({}, { replace: true })} />
              </span>
            )}
          </div>
        }
      />
      <LabelRow wide>{list}</LabelRow>
    </>
  );
}

function RunRows({ runs }: { runs: Run[] }) {
  return (
    <Ledger columns={COLUMNS}>
      {runs.map((run) => (
        <LedgerRow
          key={run.id}
          to={`/studio/runs/${run.id}`}
          className={run.state === "expired" ? "is-faded" : undefined}
          cells={[
            <>
              {run.agent} <span className="quiet">{formatMoment(run.created_at)}</span>
            </>,
            run.summary || <span className="quiet">no summary yet</span>,
            <span className="quiet">{describeRunWork(run)}</span>,
            <span className="quiet">{describeRunState(run)}</span>,
          ]}
        />
      ))}
    </Ledger>
  );
}
