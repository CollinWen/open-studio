/**
 * StudioViewChoice: how one of the studio's lists is shown, as the board's
 * own marks: a dot for a grid of framed cards (the entries' picture grid,
 * or cards for assistants and runs), three lines for rows. Kept in the URL
 * (?view=grid; rows, the default, is left out) so every view is a link.
 *
 * Sits in the control band of the studio's entries, assistants and runs
 * (EntryIndex, AssistantManager, RunList); useStudioView reads the pick.
 */

import { useSearchParams } from "react-router-dom";
import { Icon } from "../../components/Icon";
import { Dot, MarkChoice } from "../../components/MarkChoice";

export type StudioView = "rows" | "grid";

export function useStudioView(): StudioView {
  return useSearchParams()[0].get("view") === "grid" ? "grid" : "rows";
}

export function StudioViewChoice() {
  const [, setParams] = useSearchParams();
  const view = useStudioView();
  const pick = (next: StudioView) =>
    setParams(
      (current) => {
        const params = new URLSearchParams(current);
        if (next === "grid") params.set("view", "grid");
        else params.delete("view");
        return params;
      },
      { replace: true },
    );

  return (
    <span className="mark-list" role="group" aria-label="view">
      <MarkChoice mark={<Dot size="medium" />} label="grid" active={view === "grid"} onPick={() => pick("grid")} />
      <MarkChoice mark={<Icon name="rows" />} label="rows" active={view === "rows"} onPick={() => pick("rows")} />
    </span>
  );
}
