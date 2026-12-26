/**
 * RunList: the studio's "runs": every token issued, since each is a run (one
 * session), newest first. Each is named by its assistant and when it started
 * (formatRunName), not its id: tall rows (RunRows) in three groups, those
 * going now first, then those still open but quiet (nothing heard for a
 * while), then those that ended; or with ?view=grid cards (RunCard) in the same
 * groups. The studio holds only the newest runs; "more" under the list brings
 * older ones a page at a time (useOlderRuns). A search over its assistant, id,
 * status and summary narrows the ones brought so far. Every
 * run opens its own page (/studio/runs/<id>, RunDetail), with its log,
 * plans, comments, entries and session link.
 *
 * Used by StudioPage, which loads the runs and narrows them to one assistant on
 * ?assistant= (shown as a filled oval; clicking it shows every run again), and
 * by AssistantActivity for an assistant's latest runs (`compact`: rows only, no
 * band or groups), and by StudioNow.
 * Tokens are issued from an assistant's page (AssistantDetail), not here.
 */

import { useSearchParams } from "react-router-dom";
import { ControlBand } from "../../components/ControlBand";
import { LabelRow } from "../../components/LabelRow";
import { PageSection } from "../../components/PageSection";
import { SearchField } from "../../components/SearchField";
import { LoadingWord } from "../../components/LoadingWord";
import { WordChoice } from "../../components/WordChoice";
import type { Run } from "../../types/run";
import type { Assistant } from "../../types/assistant";
import { isGoing, runPhase } from "../entries/runPhase";
import { matchesSearch } from "./matchesSearch";
import { RunCard } from "./RunCard";
import { RunRows } from "./RunRows";
import { StudioCards } from "./StudioCard";
import { StudioViewChoice, useStudioView } from "./StudioViewChoice";
import { useOlderRuns } from "./useOlderRuns";

/** The runs by how they stand, each group in the order they came. */
function groupRuns(runs: Run[]): [string, Run[]][] {
  const going = runs.filter(isGoing);
  const quiet = runs.filter((run) => runPhase(run) === "quiet");
  const ended = runs.filter((run) => !going.includes(run) && !quiet.includes(run));
  const groups: [string, Run[]][] = [
    ["Going now", going],
    ["Open, but quiet", quiet],
    ["Ended", ended],
  ];
  return groups.filter(([, group]) => group.length > 0);
}

interface Props {
  runs: Run[];
  assistants: Assistant[];
  /** Every run known, when `runs` is only some of them. */
  allRuns?: Run[];
  /** Set when the list is narrowed to one assistant's runs. */
  assistant?: string;
  /** Rows only, without the control band: an assistant's latest runs on its page. */
  compact?: boolean;
  /** All one assistant's, on its own page: its name is left out. */
  ofOne?: boolean;
  query?: string;
  onSearch?: (words: string) => void;
}

export function RunList({ runs: newest, assistants, allRuns = newest, assistant, compact = false, ofOne = false, query = "", onSearch }: Props) {
  const view = useStudioView();
  const [, setParams] = useSearchParams();
  const older = useOlderRuns(newest, assistant);
  const runs = compact ? newest : older.runs;
  const shown = runs.filter((run) => matchesSearch(query, run.assistant, run.id, run.status, run.summary));

  const list =
    runs.length === 0 ? (
      <p className="quiet">No runs yet. Issue a token from an assistant's page to start one.</p>
    ) : shown.length === 0 ? (
      <p className="quiet">{older.hasMore ? `None of the newest ${runs.length} runs matches that; more brings older ones.` : "No run matches that."}</p>
    ) : compact ? (
      <RunRows runs={shown} assistants={assistants} allRuns={allRuns} ofOne={ofOne} />
    ) : (
      <div className="page-sections">
        {groupRuns(shown).map(([caption, group]) => (
          <PageSection key={caption} caption={`${caption} (${group.length})`}>
            {view === "grid" ? (
              <StudioCards>
                {group.map((run) => (
                  <RunCard key={run.id} run={run} />
                ))}
              </StudioCards>
            ) : (
              <RunRows runs={group} assistants={assistants} allRuns={allRuns} />
            )}
          </PageSection>
        ))}
      </div>
    );

  if (compact) return list;
  return (
    <>
      <ControlBand
        label="Runs"
        controls={
          <div className="browse-controls">
            {onSearch && <SearchField value={query} onSearch={onSearch} placeholder="assistants, status, summaries" />}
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
      <LabelRow wide>
        {list}
        {older.hasMore && !older.loading && (
          <button type="button" className="quiet" onClick={older.more}>
            more
          </button>
        )}
        {older.loading && <LoadingWord />}
      </LabelRow>
    </>
  );
}
