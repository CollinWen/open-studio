/**
 * RunList: the studio's "runs": every token issued, since each is a run (one
 * session), newest first. Each is named by its assistant and when it started
 * (formatRunName), not its id: rows of a Ledger (the run, its summary, what
 * it did, counted, and its state), or with ?view=grid cards
 * (RunCard); a search over its assistant, id and summary narrows them. Every
 * run opens its own page (/studio/runs/<id>, RunDetail),
 * with its plans, comments, entries and session link. A run that ran out
 * without finishing is faded.
 *
 * Used by StudioPage, which loads the runs and narrows them to one assistant on
 * ?assistant= (shown as a filled oval; clicking it shows every run again), and
 * by AssistantActivity for an assistant's latest runs (`compact`: rows only, no band),
 * and by StudioNow, whose live runs show what each says it's doing (`middle`
 * "status") in place of a summary they can't have yet.
 * Tokens are issued from an assistant's page (AssistantDetail), not here.
 */

import { useSearchParams } from "react-router-dom";
import { ControlBand } from "../../components/ControlBand";
import { LabelRow } from "../../components/LabelRow";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import { SearchField } from "../../components/SearchField";
import { WordChoice } from "../../components/WordChoice";
import type { Run } from "../../types/run";
import { describeRunState, describeRunWork } from "./describeRunState";
import { formatMoment } from "./formatRunName";
import { matchesSearch } from "./matchesSearch";
import { RunCard } from "./RunCard";
import { StudioCards } from "./StudioCard";
import { StudioViewChoice, useStudioView } from "./StudioViewChoice";

// The middle column: what the run said when it finished, or what it says it's doing now.
type Middle = "summary" | "status";
const MIDDLE_LABELS: Record<Middle, string> = { summary: "summary", status: "doing now" };

function columnsFor(middle: Middle) {
  return [
    { label: "run", span: 3 },
    { label: MIDDLE_LABELS[middle], span: 5 },
    { label: "what it did", span: 2 },
    { label: "state", span: 2 },
  ];
}

interface Props {
  runs: Run[];
  /** Set when the list is narrowed to one assistant's runs. */
  assistant?: string;
  /** Rows only, without the control band: an assistant's latest runs on its page. */
  compact?: boolean;
  /** The middle column: "summary" (the default) or "status", for live runs. */
  middle?: Middle;
  query?: string;
  onSearch?: (words: string) => void;
}

export function RunList({ runs, assistant, compact = false, middle = "summary", query = "", onSearch }: Props) {
  const view = useStudioView();
  const [, setParams] = useSearchParams();
  const shown = runs.filter((run) => matchesSearch(query, run.assistant, run.id, run.summary));

  const list =
    runs.length === 0 ? (
      <p className="quiet">No runs yet. Issue a token from an assistant's page to start one.</p>
    ) : shown.length === 0 ? (
      <p className="quiet">No run matches that.</p>
    ) : view === "grid" && !compact ? (
      <StudioCards>
        {shown.map((run) => (
          <RunCard key={run.id} run={run} />
        ))}
      </StudioCards>
    ) : (
      <RunRows runs={shown} middle={middle} />
    );

  if (compact) return list;
  return (
    <>
      <ControlBand
        label="Runs"
        controls={
          <div className="browse-controls">
            {onSearch && <SearchField value={query} onSearch={onSearch} placeholder="assistants and summaries" />}
            <StudioViewChoice />
            {assistant && (
              <span className="word-list is-ovals">
                <WordChoice
                  label={`${assistant}'s runs`}
                  look="oval"
                  active
                  onPick={() =>
                    setParams(
                      (current) => {
                        const next = new URLSearchParams(current);
                        next.delete("assistant");
                        return next;
                      },
                      { replace: true },
                    )
                  }
                />
              </span>
            )}
          </div>
        }
      />
      <LabelRow wide>{list}</LabelRow>
    </>
  );
}

function RunRows({ runs, middle }: { runs: Run[]; middle: Middle }) {
  return (
    <Ledger columns={columnsFor(middle)}>
      {runs.map((run) => (
        <LedgerRow
          key={run.id}
          to={`/studio/runs/${run.id}`}
          className={run.state === "expired" ? "is-faded" : undefined}
          cells={[
            <>
              {run.assistant} <span className="quiet">{formatMoment(run.created_at)}</span>
            </>,
            middle === "status"
              ? run.status || <span className="quiet">no status yet</span>
              : run.summary || <span className="quiet">no summary yet</span>,
            <span className="quiet">{describeRunWork(run)}</span>,
            <span className="quiet">{describeRunState(run)}</span>,
          ]}
        />
      ))}
    </Ledger>
  );
}
