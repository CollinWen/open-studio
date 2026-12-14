/**
 * TagNotesEditor: the studio's "tags": every tag as a Ledger line, to write
 * its description (shown as a board's intro when the tag is picked) and set
 * its importance: key (listed first, in black), normal, or hidden (left off
 * the tag line). The control band searches the tags (name and description)
 * and picks rows or grid; in the grid, each tag is a card (its count,
 * importance and description) that opens the studio's entries searched
 * for it.
 *
 * Used by StudioPage, which loads the tags.
 */

import { useState } from "react";
import { saveTagNotes } from "../../api/tagsApi";
import { ControlBand } from "../../components/ControlBand";
import { LabelRow } from "../../components/LabelRow";
import { LoadingWord } from "../../components/LoadingWord";
import { Ledger } from "../../components/Ledger";
import { LedgerRow } from "../../components/LedgerRow";
import { SearchField } from "../../components/SearchField";
import { WordChoice } from "../../components/WordChoice";
import type { Tag, TagImportance } from "../../types/entry";
import { TextEditor } from "../../components/TextEditor";
import { matchesSearch } from "./matchesSearch";
import { StudioCard, StudioCards } from "./StudioCard";
import { StudioViewChoice, useStudioView } from "./StudioViewChoice";

interface Props {
  tags: Tag[];
  query: string;
  onSearch: (words: string) => void;
}

const COLUMNS = [
  { label: "tag", span: 3 },
  { label: "what it means to me", span: 6 },
  { label: "importance", span: 3 },
];

const IMPORTANCE_LABELS: [TagImportance, string][] = [
  [1, "key"],
  [0, "normal"],
  [-1, "hidden"],
];

export function TagNotesEditor({ tags, query, onSearch }: Props) {
  const view = useStudioView();
  const shown = tags.filter((tag) => matchesSearch(query, tag.name, tag.description));
  const importanceOf = (tag: Tag) => IMPORTANCE_LABELS.find(([value]) => value === tag.importance)?.[1];

  return (
    <>
      <ControlBand
        label="Tags"
        controls={
          <div className="browse-controls">
            <SearchField value={query} onSearch={onSearch} placeholder="tags and what they mean" />
            <StudioViewChoice />
          </div>
        }
      />
      <LabelRow wide>
        {shown.length === 0 && <p className="quiet">No tag matches that.</p>}
        {view === "grid" && (
          <StudioCards>
            {shown.map((tag) => (
              <StudioCard
                key={tag.name}
                to={`/studio/entries?q=${encodeURIComponent(tag.name)}&view=grid`}
                faded={tag.importance === -1}
                title={tag.name}
              >
                <span className="quiet">
                  {tag.count} entries · {importanceOf(tag)}
                </span>
                <span className="entry-card-why">{tag.description || "no description yet"}</span>
              </StudioCard>
            ))}
          </StudioCards>
        )}
        {view === "rows" && shown.length > 0 && (
          <Ledger columns={COLUMNS}>
            {shown.map((tag) => (
              <TagNotesRow key={tag.name} tag={tag} />
            ))}
          </Ledger>
        )}
      </LabelRow>
    </>
  );
}

const SAVING = "saving…";

function TagNotesRow({ tag }: { tag: Tag }) {
  const [description, setDescription] = useState(tag.description);
  const [importance, setImportance] = useState<TagImportance>(tag.importance);
  const [status, setStatus] = useState("");

  async function save(next: { description: string; importance: TagImportance }) {
    setStatus(SAVING);
    try {
      await saveTagNotes(tag.name, next);
      setStatus("saved");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : String(error));
    }
  }

  return (
    <LedgerRow
      cells={[
        <>
          {tag.name} <span className="quiet">{tag.count}</span>
          <span className="quiet ledger-note">{status === SAVING ? <LoadingWord>{status}</LoadingWord> : status}</span>
        </>,
        <TextEditor
          compact
          rows={1}
          placeholder="saved when you click away"
          value={description}
          onChange={setDescription}
          onBlur={() => description !== tag.description && save({ description, importance })}
        />,
        <span className="word-list">
          {IMPORTANCE_LABELS.map(([value, label]) => (
            <WordChoice
              key={label}
              label={label}
              active={importance === value}
              onPick={() => {
                setImportance(value);
                save({ description, importance: value });
              }}
            />
          ))}
        </span>,
      ]}
    />
  );
}
