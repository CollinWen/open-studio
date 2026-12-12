/**
 * DeleteChoice: "delete", for something that takes other things with it (a
 * board's entries, what a run added). Picked, it turns in place into a line
 * that says what's about to go and offers each way to delete it, plus
 * "cancel", so the owner chooses there and then, with no window. While one
 * runs it says "deleting"; a refusal shows beside the words.
 *
 * Used by BoardRow (a board in the studio's list) and RunDetail (a run's page).
 */

import { useState } from "react";
import { LoadingWord } from "../../components/LoadingWord";

export interface DeleteOption {
  label: string;
  onPick: () => Promise<unknown>;
}

interface Props {
  /** What the line says once "delete" is picked ("Delete Bread?"). */
  question: string;
  options: DeleteOption[];
}

export function DeleteChoice({ question, options }: Props) {
  const [asking, setAsking] = useState(false);
  const [status, setStatus] = useState("");

  const pick = (option: DeleteOption) => {
    setStatus("deleting");
    option.onPick().catch((error) => setStatus(error instanceof Error ? error.message : String(error)));
  };

  if (!asking) {
    return (
      <button type="button" className="square quiet" onClick={() => setAsking(true)}>
        delete
      </button>
    );
  }
  return (
    <span className="word-list delete-choice" role="group" aria-label={question}>
      <span>{question}</span>
      {options.map((option) => (
        <button key={option.label} type="button" className="square" onClick={() => pick(option)} disabled={status === "deleting"}>
          {option.label}
        </button>
      ))}
      <button type="button" className="square quiet" onClick={() => (setAsking(false), setStatus(""))}>
        cancel
      </button>
      {status === "deleting" ? <LoadingWord>deleting</LoadingWord> : status && <span className="quiet">{status}</span>}
    </span>
  );
}
