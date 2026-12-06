/**
 * RunCard: one run as a card in the studio's grid of runs (StudioCard):
 * its assistant and when it started (formatRunName), its state, what it did,
 * counted, and the first lines of its summary. The whole card opens the
 * run's page (/studio/runs/<id>). A run that ran out without finishing fades.
 *
 * Used by RunList (?view=grid).
 */

import type { Run } from "../../types/run";
import { describeRunState, describeRunWork } from "./describeRunState";
import { formatMoment } from "./formatRunName";
import { StudioCard } from "./StudioCard";

export function RunCard({ run }: { run: Run }) {
  return (
    <StudioCard to={`/studio/runs/${run.id}`} faded={run.state === "expired"} title={run.assistant}>
      <span className="quiet">{formatMoment(run.created_at)}</span>
      <span>{describeRunState(run)}</span>
      <span className="quiet">{describeRunWork(run)}</span>
      {run.summary && <span className="entry-card-why">{run.summary}</span>}
    </StudioCard>
  );
}
