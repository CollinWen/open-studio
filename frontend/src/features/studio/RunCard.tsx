/**
 * RunCard: one run as a framed card in the studio's grid of runs: its
 * agent and when it started (formatRunName), its state, what it did,
 * counted, and the first lines of its summary. The whole card opens the
 * run's page (/studio/runs/<id>). A run that ran out without finishing fades.
 *
 * Used by RunList and AgentDetail (?view=grid). Looks: .studio-card in
 * styles/studio.css, on the entry cards' frame (board.css).
 */

import { Link } from "react-router-dom";
import type { Run } from "../../types/run";
import { describeRunState, describeRunWork } from "./describeRunState";
import { formatMoment } from "./formatRunName";

export function RunCard({ run }: { run: Run }) {
  return (
    <Link
      to={`/studio/runs/${run.id}`}
      className={["entry-card", "studio-card", run.state === "expired" && "is-faded"].filter(Boolean).join(" ")}
    >
      <span className="entry-card-title">{run.agent}</span>
      <span className="quiet">{formatMoment(run.created_at)}</span>
      <span>{describeRunState(run)}</span>
      <span className="quiet">{describeRunWork(run)}</span>
      {run.summary && <span className="entry-card-why">{run.summary}</span>}
    </Link>
  );
}
