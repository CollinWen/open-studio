/**
 * RunCard: one run as a card in the studio's grid of runs (StudioCard):
 * its assistant and when it started, its phase and since when, what it did,
 * counted, and the first lines of its summary (or, still going, its status).
 * The whole card opens the run's page (/studio/runs/<id>).
 *
 * Used by RunList (?view=grid).
 */

import type { Run } from "../../types/run";
import { describeRunMoment, runPhase } from "../entries/runPhase";
import { RunStateMark } from "../entries/RunStateMark";
import { describeRunWork } from "./describeRunWork";
import { formatMoment } from "./formatRunName";
import { StudioCard } from "./StudioCard";

export function RunCard({ run }: { run: Run }) {
  return (
    <StudioCard to={`/studio/runs/${run.id}`} title={run.assistant}>
      <span className="quiet">{formatMoment(run.created_at)}</span>
      <span>
        <RunStateMark phase={runPhase(run)} /> <span className="quiet">{describeRunMoment(run)}</span>
      </span>
      <span className="quiet">{describeRunWork(run).join(" · ")}</span>
      {(run.summary || run.status) && <span className="entry-card-why">{run.summary || run.status}</span>}
    </StudioCard>
  );
}
