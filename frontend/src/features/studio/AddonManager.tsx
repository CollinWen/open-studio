/**
 * AddonManager: the studio's "add-ons": everything an assistant can be given
 * beyond the studio, each defined once for every assistant. The control band
 * holds a search (name, service, guide), rows or grid, and "add add-on".
 * Below, a Ledger of every add-on (or, with ?view=grid, a card for each,
 * which opens its guide): its name and what it
 * is (the first line of its guide), what provides it (the sandbox's own
 * tool, the studio's own, or a Composio toolkit), the account it acts as
 * (with "connect", which signs in on Composio's own page), the assistants
 * that use it, and "guide" and "remove" (web, code, github, search and read stay).
 *
 * "add add-on" opens AddonForm in a window (?add-addon); once it's added,
 * the same window shows its guide, written from a template, to change
 * (?addon=<name>: AddonGuideEditor; under it, a Composio add-on's tools,
 * AddonToolList, and for one that runs through the studio, every run's calls
 * to it, AddonCallList). Which assistants use an add-on, and what each may do
 * with it (on · ask · off per action), is set on each assistant's page.
 *
 * Used by StudioPage, which loads the add-ons and assistants.
 */

import { useState } from "react";
import { Link } from "react-router-dom";
import { removeAddon } from "../../api/addonsApi";
import { ControlBand } from "../../components/ControlBand";
import { Icon } from "../../components/Icon";
import { LabelRow } from "../../components/LabelRow";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import { PaperWindow } from "../../components/PaperWindow";
import type { Addon } from "../../types/addon";
import type { Assistant } from "../../types/assistant";
import { AddonForm } from "./AddonForm";
import { AddonGuideEditor } from "./AddonGuideEditor";
import { AddonCallList } from "./AddonCallList";
import { AddonToolList } from "./AddonToolList";
import { SearchField } from "../../components/SearchField";
import { matchesSearch } from "./matchesSearch";
import { StudioCard, StudioCards } from "./StudioCard";
import { StudioViewChoice, useStudioView } from "./StudioViewChoice";
import { summarizeAddon } from "./addonSummary";
import { useAddonConnection } from "./useAddonConnection";
import { useAddonWindowParam } from "./useAddonWindowParam";

interface Props {
  addons: Addon[];
  assistants: Assistant[];
  query: string;
  onSearch: (words: string) => void;
  onChanged: () => void;
}

/** What provides each kind of add-on, in words. */
const PROVIDERS: Record<Addon["kind"], string> = { sandbox: "the sandbox", studio: "the studio", composio: "Composio" };

const COLUMNS = [
  { label: "add-on", span: 4 },
  { label: "provided by", span: 2 },
  { label: "acts as", span: 2 },
  { label: "used by", span: 2 },
  { label: "manage", span: 2 },
];

export function AddonManager({ addons, assistants, query, onSearch, onChanged }: Props) {
  const windows = useAddonWindowParam();
  const view = useStudioView();
  const shown = addons.filter((addon) => matchesSearch(query, addon.name, addon.service, addon.guide));
  const usersOf = (addon: Addon) => assistants.filter((assistant) => assistant.addons.includes(addon.name));
  const connection = useAddonConnection(onChanged);
  const [message, setMessage] = useState("");
  // Just added: its window opens before the reloaded list has it.
  const [added, setAdded] = useState<Addon | null>(null);
  const open =
    addons.find((addon) => addon.name === windows.openAddon) ??
    (added && added.name === windows.openAddon ? added : null);

  const remove = (addon: Addon) =>
    window.confirm(`Remove ${addon.name}? Assistants that have it lose it, and so do their runs.`) &&
    removeAddon(addon.name)
      .then(() => setMessage(""))
      .catch((error) => setMessage(error instanceof Error ? error.message : String(error)))
      .finally(onChanged);

  return (
    <>
      <ControlBand
        label="Add-ons"
        controls={
          <div className="browse-controls">
            <SearchField value={query} onSearch={onSearch} placeholder="names and guides" />
            <StudioViewChoice />
            <button type="button" className="square quiet" onClick={windows.openNewAddon}>
              <Icon name="plus" /> add add-on
            </button>
            {(message || connection.message) && <span>{message || connection.message}</span>}
          </div>
        }
      />
      <LabelRow wide>
        {shown.length === 0 && <p className="quiet">No add-on matches that.</p>}
        {view === "grid" && (
          <StudioCards>
            {shown.map((addon) => (
              <StudioCard key={addon.name} title={addon.name} onOpen={() => windows.openAddonGuide(addon.name)}>
                <span className="quiet">
                  {PROVIDERS[addon.kind]} · {addon.service}
                </span>
                <span className="quiet">
                  {addon.kind === "composio" ? addon.account || "not connected" : "nothing to connect"} ·{" "}
                  {usersOf(addon).map((assistant) => assistant.name).join(", ") || "no assistant yet"}
                </span>
                <span className="entry-card-why">{summarizeAddon(addon.guide)}</span>
              </StudioCard>
            ))}
          </StudioCards>
        )}
        {view === "rows" && shown.length > 0 && (
          <Ledger columns={COLUMNS}>
            {shown.map((addon) => {
              const users = usersOf(addon);
              return (
                <LedgerRow
                  key={addon.name}
                  cells={[
                    <>
                      {addon.name}
                      <span className="quiet ledger-note">{summarizeAddon(addon.guide)}</span>
                    </>,
                    <span className="quiet">
                      {PROVIDERS[addon.kind]}
                      <span className="ledger-note">{addon.service}</span>
                    </span>,
                    addon.kind !== "composio" ? (
                      <span className="quiet">nothing to connect</span>
                    ) : (
                      <span className="word-list">
                        <span className="quiet">{addon.account || "not connected"}</span>
                        <button type="button" onClick={() => connection.connect(addon.name)}>
                          {addon.account ? "reconnect" : "connect"}
                        </button>
                      </span>
                    ),
                    users.length ? (
                      <span className="word-list">
                        {users.map((assistant) => (
                          <Link key={assistant.name} to={`/studio/assistants/${assistant.id}`}>
                            {assistant.name}
                          </Link>
                        ))}
                      </span>
                    ) : (
                      <span className="quiet">no assistant yet</span>
                    ),
                    <span className="word-list">
                      <button type="button" className="quiet" onClick={() => windows.openAddonGuide(addon.name)}>
                        guide
                      </button>
                      {!addon.built_in && (
                        <button type="button" className="quiet" onClick={() => remove(addon)}>
                          remove
                        </button>
                      )}
                    </span>,
                  ]}
                />
              );
            })}
          </Ledger>
        )}
      </LabelRow>

      <PaperWindow
        open={windows.isAddingAddon || open !== null}
        title={open ? `${open.name}: its guide, in every AGENTS.md that has it` : "Add an add-on"}
        onClose={windows.closeAddonWindows}
      >
        {windows.isAddingAddon && (
          <AddonForm
            onAdded={(addon) => {
              setAdded(addon);
              onChanged();
              windows.openAddonGuide(addon.name);
            }}
            onCancel={windows.closeAddonWindows}
          />
        )}
        {open && (
          <>
            <AddonGuideEditor
              key={open.name}
              addon={open}
              onSaved={() => {
                onChanged();
                windows.closeAddonWindows();
              }}
              onCancel={windows.closeAddonWindows}
            />
            {open.kind === "composio" && <AddonToolList key={`${open.name}-tools`} addon={open} />}
            {open.kind !== "sandbox" && (
              <div className="addon-tools">
                <p className="quiet">every run's calls to it</p>
                <AddonCallList key={`${open.name}-calls`} addon={open.name} />
              </div>
            )}
          </>
        )}
      </PaperWindow>
    </>
  );
}
