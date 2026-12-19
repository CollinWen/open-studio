/**
 * BoardRow: one board in the studio's list of boards. Its name and brief
 * are changed in place, each saved when you click away; under the name, its
 * address (a link to it), how many entries it holds, and "delete"
 * (DeleteChoice), which asks whether its entries move home or go with it.
 * Home is never deleted. Last, how the board opens (BoardOpensOn: its
 * default view and order), each pick saved at once.
 *
 * Used by BoardManager.
 */

import { useState } from "react";
import { Link } from "react-router-dom";
import { deleteBoard, updateBoard } from "../../api/boardsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { LedgerRow } from "../../components/LedgerRow";
import { TextEditor } from "../../components/TextEditor";
import type { Board } from "../../types/entry";
import { boardPath, HOME_BOARD } from "../grid/boardPath";
import { BoardOpensOn } from "./BoardOpensOn";
import { DeleteChoice } from "./DeleteChoice";

interface Props {
  board: Board;
  entryCount: number;
  onDeleted: () => void;
}

const SAVING = "saving…";

export function BoardRow({ board, entryCount, onDeleted }: Props) {
  const [name, setName] = useState(board.name);
  const [description, setDescription] = useState(board.description);
  const [opensOn, setOpensOn] = useState({ default_view: board.default_view, default_sort: board.default_sort });
  const [status, setStatus] = useState("");

  const save = (changes: Parameters<typeof updateBoard>[1]) => {
    setStatus(SAVING);
    updateBoard(board.slug, changes)
      .then(() => setStatus("saved"))
      .catch((error) => setStatus(error instanceof Error ? error.message : String(error)));
  };
  const remove = (entries: "home" | "delete") => () => deleteBoard(board.slug, entries).then(onDeleted);
  const entriesWord = entryCount === 1 ? "its entry" : `its ${entryCount} entries`;

  return (
    <LedgerRow
      cells={[
        <>
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            onBlur={() => name.trim() && name !== board.name && save({ name: name.trim() })}
          />
          <span className="ledger-note word-list">
            <Link to={boardPath(board.slug)} className="quiet">
              {boardPath(board.slug)}
            </Link>
            <span className="quiet">{entryCount === 1 ? "1 entry" : `${entryCount} entries`}</span>
            {board.slug !== HOME_BOARD && (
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
            )}
            {status && <span className="quiet">{status === SAVING ? <LoadingWord>{status}</LoadingWord> : status}</span>}
          </span>
        </>,
        <TextEditor
          compact
          rows={2}
          placeholder="what this board is for (saved when you click away)"
          value={description}
          onChange={setDescription}
          onBlur={() => description !== board.description && save({ description })}
        />,
        <BoardOpensOn
          board={{ ...board, ...opensOn }}
          onChange={(changes) => {
            setOpensOn((current) => ({ ...current, ...changes }));
            save(changes);
          }}
        />,
      ]}
    />
  );
}
