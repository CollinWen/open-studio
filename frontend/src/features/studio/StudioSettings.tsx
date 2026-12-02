/**
 * StudioSettings: the studio's settings ( /studio/settings, the cog at the
 * end of the section line): for now, signing out (the paper, light or
 * dark, is picked in the footer). A caption over each, like the facts on
 * an entry page. More settings go here as they come.
 *
 * Used by StudioPage, which signs the page out when "sign out" is picked.
 */

import { LabelRow } from "../../components/LabelRow";

export function StudioSettings({ onSignOut }: { onSignOut: () => void }) {
  return (
    <LabelRow wide>
      <dl className="fact-list settings-list">
        <div>
          <dt>Signed in as the owner</dt>
          <dd>
            <button type="button" className="square quiet" onClick={onSignOut}>
              sign out
            </button>
          </dd>
        </div>
      </dl>
    </LabelRow>
  );
}
