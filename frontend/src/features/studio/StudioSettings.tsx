/**
 * StudioSettings: the studio's settings ( /studio/settings, the cog at the
 * end of the section line), in three sections, each opened by a hairline:
 * the owner (signing out), the phone linked for texting the studio
 * (PhoneLinkSetting), and the model each job uses (ModelSettings: tags,
 * skills, pictures, embeddings, runs, texting, voice). Each setting is one row on the
 * page's columns (.setting-row): its name, its field, what it does. The paper,
 * light or dark, is picked in the footer. More settings go here as they come.
 *
 * Used by StudioPage, which signs the page out when "sign out" is picked.
 */

import { LabelRow } from "../../components/LabelRow";
import { PageSection } from "../../components/PageSection";
import { ModelSettings } from "./ModelSettings";
import { PhoneLinkSetting } from "./PhoneLinkSetting";

export function StudioSettings({ onSignOut }: { onSignOut: () => void }) {
  return (
    <LabelRow wide>
      <div className="settings">
        <PageSection
          caption="Owner"
          actions={
            <button type="button" className="square quiet" onClick={onSignOut}>
              sign out
            </button>
          }
        >
          <p className="setting-note">You're signed in as the owner in this browser.</p>
        </PageSection>
        <PhoneLinkSetting />
        <ModelSettings />
      </div>
    </LabelRow>
  );
}
