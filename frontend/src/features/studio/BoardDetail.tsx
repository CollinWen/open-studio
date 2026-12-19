/**
 * BoardDetail ( /studio/boards/<slug> ): one board's settings on one page,
 * under its name (StudioPage sets the name as the intro), in the shape of
 * an assistant's page. The control band holds "open the board". Under it:
 *
 *   setup   (the narrow column) its name, address, how it opens, the
 *           assistants signed on to it, and delete (BoardSetup)
 *   brief   what the board is for, the one long text, which assistants
 *           read and the board shows beside its name; saved when you
 *           leave it
 *   newest  its latest entries, as rows, each opening its page
 *
 * Used by StudioPage, which loads the boards, entries and assistants.
 * Looks: .assistant-layout in styles/studio.css (the same two columns).
 */

import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { updateBoard } from "../../api/boardsApi";
import { ControlBand } from "../../components/ControlBand";
import { LabelRow } from "../../components/LabelRow";
import { LoadingWord } from "../../components/LoadingWord";
import { PageSection } from "../../components/PageSection";
import { TextEditor } from "../../components/TextEditor";
import type { Assistant } from "../../types/assistant";
import type { Board, Entry } from "../../types/entry";
import { boardPath } from "../grid/boardPath";
import { EntryRows } from "../grid/EntryRows";
import { sortEntries } from "../grid/sortEntries";
import { BoardSetup } from "./BoardSetup";

interface Props {
  board: Board;
  entries: Entry[];
  assistants: Assistant[];
  onChanged: () => void;
}

const NEWEST_COUNT = 8;
const NO_HIGHLIGHT = { tag: null, range: null };

export function BoardDetail({ board, entries, assistants, onChanged }: Props) {
  const navigate = useNavigate();
  const [brief, setBrief] = useState(board.description);
  const [status, setStatus] = useState("");
  const its = entries.filter((entry) => entry.board === board.slug);
  const newest = sortEntries(its, "recent").slice(0, NEWEST_COUNT);

  const saveBrief = () => {
    if (brief.trim() === board.description) return;
    setStatus("saving");
    updateBoard(board.slug, { description: brief.trim() })
      .then(() => setStatus("saved"))
      .then(onChanged)
      .catch((error) => setStatus(error instanceof Error ? error.message : String(error)));
  };

  return (
    <>
      <ControlBand
        label="Board"
        controls={
          <div className="browse-controls word-list">
            <Link to={boardPath(board.slug)} className="square is-primary">
              open the board
            </Link>
          </div>
        }
      />
      <LabelRow wide>
        <div className="assistant-layout">
          <BoardSetup
            key={board.slug}
            board={board}
            entryCount={its.length}
            assistants={assistants}
            onChanged={onChanged}
            onDeleted={() => {
              onChanged();
              navigate("/studio/boards");
            }}
          />
          <div className="assistant-main">
            <PageSection
              id="brief"
              caption="Brief: what belongs here (assistants read this)"
              actions={status === "saving" ? <LoadingWord>saving</LoadingWord> : status && <span className="quiet">{status}</span>}
            >
              <TextEditor
                rows={4}
                label="brief"
                placeholder="what this board is for, and what to look for"
                value={brief}
                onChange={setBrief}
                onBlur={saveBrief}
              />
            </PageSection>
            <PageSection id="newest" caption={`Newest (${its.length} in all)`}>
              {newest.length === 0 ? (
                <p className="quiet">Nothing here yet.</p>
              ) : (
                <EntryRows entries={newest} highlight={NO_HIGHLIGHT} />
              )}
            </PageSection>
          </div>
        </div>
      </LabelRow>
    </>
  );
}
