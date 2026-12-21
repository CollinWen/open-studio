/**
 * BoardManager: the studio's "boards" (spaces). The control band searches
 * them (name, address, brief, assistants) and, on its second line, adds
 * one: a name (its address, /b/<slug>, is made from it), a brief (what
 * assistants read as what to look for), and a plus. Below, a card for each
 * board (always cards: a board is a few lines to read, not a row to edit):
 * its name, address and entry count, how it opens, its assistants and its
 * brief. A card opens the board's own page in the studio, where all of it
 * is changed (BoardDetail). Which assistants may add to a board is set on
 * each assistant's page.
 *
 * Used by StudioPage, which loads the boards.
 */

import { useState } from "react";
import { Link } from "react-router-dom";
import { createBoard } from "../../api/boardsApi";
import { ControlBand } from "../../components/ControlBand";
import { Icon } from "../../components/Icon";
import { LabelRow } from "../../components/LabelRow";
import type { Board } from "../../types/entry";
import { boardPath } from "../grid/boardPath";
import { SearchField } from "../../components/SearchField";
import { matchesSearch } from "./matchesSearch";
import { StudioCard, StudioCards } from "./StudioCard";

interface Props {
  boards: Board[];
  /** How many entries each board holds, by its slug. */
  entryCounts: Record<string, number>;
  query: string;
  onSearch: (words: string) => void;
  onChanged: () => void;
}

export function BoardManager({ boards, entryCounts, query, onSearch, onChanged }: Props) {
  const shown = boards.filter((board) =>
    matchesSearch(query, board.name, board.slug, board.description, board.assistants.join(" ")),
  );
  const [name, setName] = useState("");
  const [brief, setBrief] = useState("");
  const [message, setMessage] = useState("");

  const add = () =>
    createBoard({ slug: slugFor(name), name: name.trim(), description: brief.trim() })
      .then(() => {
        setName("");
        setBrief("");
        setMessage("");
        onChanged();
      })
      .catch((error) => setMessage(error instanceof Error ? error.message : String(error)));

  return (
    <>
      <ControlBand
        label="Boards"
        controls={
          <div className="browse-controls">
            <SearchField value={query} onSearch={onSearch} placeholder="names and briefs" />
          </div>
        }
      >
        <LabelRow>
          <form
            className="browse-controls"
            onSubmit={(event) => {
              event.preventDefault();
              add();
            }}
          >
            <input placeholder="name" value={name} onChange={(event) => setName(event.target.value)} />
            <input
              className="is-long"
              placeholder="what it's for"
              value={brief}
              onChange={(event) => setBrief(event.target.value)}
            />
            <button type="submit" className="icon-button" aria-label="add board" disabled={!slugFor(name)}>
              <Icon name="plus" />
            </button>
            <span className="quiet">{message || (slugFor(name) && `/b/${slugFor(name)}`)}</span>
          </form>
        </LabelRow>
      </ControlBand>
      <LabelRow wide>
        {shown.length === 0 && <p className="quiet">No board matches that.</p>}
        {shown.length > 0 && (
          <StudioCards>
            {shown.map((board) => (
              <StudioCard key={board.slug} to={`/studio/boards/${board.slug}`} title={board.name}>
                <span className="quiet">
                  {boardPath(board.slug)} · {entryCounts[board.slug] ?? 0} entries
                </span>
                <span className="quiet">
                  opens on {board.default_view} · {board.default_sort}
                </span>
                <span className="quiet">{board.assistants.length ? `assistants: ${board.assistants.join(", ")}` : "no assistants"}</span>
                {board.description && <span className="entry-card-why">{board.description}</span>}
              </StudioCard>
            ))}
          </StudioCards>
        )}
      </LabelRow>
    </>
  );
}

/** Lowercase letters, digits and dashes, as the backend expects: "Paper Folding" → "paper-folding". */
function slugFor(name: string): string {
  return name
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 40);
}
