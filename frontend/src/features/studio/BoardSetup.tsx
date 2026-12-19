/**
 * BoardSetup: the "setup" frame of a board's page in the studio, every
 * setting shown and changed in place: its name (saved when you leave the
 * field), its address (a link to the board) and how many entries it holds,
 * how it opens (BoardOpensOn: its view and order, saved at once), the
 * assistants signed on to it (each a link to its page; who may add to a
 * board is picked on the assistant's own page), and "delete"
 * (DeleteChoice: its entries move home or go with it). Home is never
 * deleted. Each part is a fact, a small caption over its value.
 *
 * Used by BoardDetail, as the narrow column beside the brief.
 */

import { useState } from "react";
import { Link } from "react-router-dom";
import { deleteBoard, updateBoard } from "../../api/boardsApi";
import { PageSection } from "../../components/PageSection";
import type { Assistant } from "../../types/assistant";
import type { Board } from "../../types/entry";
import { boardPath, HOME_BOARD } from "../grid/boardPath";
import { BoardOpensOn } from "./BoardOpensOn";
import { DeleteChoice } from "./DeleteChoice";

interface Props {
  board: Board;
  entryCount: number;
  assistants: Assistant[];
  onChanged: () => void;
  onDeleted: () => void;
}

export function BoardSetup({ board, entryCount, assistants, onChanged, onDeleted }: Props) {
  const [name, setName] = useState(board.name);
  const [problem, setProblem] = useState("");
  const save = (changes: Parameters<typeof updateBoard>[1]) =>
    updateBoard(board.slug, changes)
      .then(() => setProblem(""))
      .then(onChanged)
      .catch((error) => setProblem(error instanceof Error ? error.message : String(error)));
  const remove = (entries: "home" | "delete") => () => deleteBoard(board.slug, entries).then(onDeleted);
  const entriesWord = entryCount === 1 ? "its entry" : `its ${entryCount} entries`;
  const signedOn = assistants.filter((assistant) => board.assistants.includes(assistant.name));

  return (
    <PageSection id="setup" caption="Setup">
      <div className="setup-facts">
        <label className="fact">
          <span className="fact-caption">name</span>
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            onBlur={() => name.trim() && name.trim() !== board.name && save({ name: name.trim() })}
            onKeyDown={(event) => event.key === "Enter" && event.currentTarget.blur()}
          />
        </label>
        <div className="fact">
          <span className="fact-caption">address</span>
          <p className="word-list">
            <Link to={boardPath(board.slug)}>{boardPath(board.slug)}</Link>
            <span className="quiet">{entryCount === 1 ? "1 entry" : `${entryCount} entries`}</span>
          </p>
        </div>
        <div className="fact">
          <span className="fact-caption">opens on</span>
          <BoardOpensOn board={board} onChange={save} />
        </div>
        <div className="fact">
          <span className="fact-caption">assistants signed on</span>
          <p className="word-list">
            {signedOn.length === 0 && <span className="quiet">none</span>}
            {signedOn.map((assistant) => (
              <Link key={assistant.id} to={`/studio/assistants/${assistant.id}`}>
                {assistant.name}
              </Link>
            ))}
          </p>
        </div>
        {problem && <p className="fact-note">{problem}</p>}
        {board.slug !== HOME_BOARD && (
          <p className="word-list">
            <DeleteChoice
              question={`Delete ${board.name}?`}
              options={
                entryCount === 0
                  ? [{ label: "delete it", onPick: remove("home") }]
                  : [
                      { label: `move ${entriesWord} home`, onPick: remove("home") },
                      { label: `delete ${entryCount === 1 ? "it" : "them"} too`, onPick: remove("delete") },
                    ]
              }
            />
          </p>
        )}
      </div>
    </PageSection>
  );
}
