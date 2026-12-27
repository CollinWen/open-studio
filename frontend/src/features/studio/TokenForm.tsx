/**
 * TokenForm: start a run for an assistant (one session). First where it runs:
 * "on the launcher" (the studio starts its sandbox on Fly now; such a run is
 * short, 20 minutes to 2 hours) or "by hand" (you get its token and kit, to
 * run it in a harness yourself; 20 minutes to 90 days). Then its task (a
 * TextEditor; what this session is for, written into its prompt; empty: you
 * tell it in its harness), the boards it may reach (all its boards, which
 * follows the assistant's boards later, or some of them), the add-ons it may use
 * (all its assistant's unless you pick fewer), the model for this run only
 * (its assistant's, or the studio's, unless you pick one) and how long it lasts. The main
 * button, a solid ink square, says what happens: "start" or "issue token".
 * The kit comes back to onIssued either way.
 *
 * Used by AssistantWindows, in a PaperWindow; TokenNotice then shows the token once.
 */

import { useState } from "react";
import { issueToken } from "../../api/runsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { TextEditor } from "../../components/TextEditor";
import { WordChoice } from "../../components/WordChoice";
import type { Assistant } from "../../types/assistant";
import { ALL_BOARDS, type RunKit } from "../../types/run";
import { ModelField } from "./ModelField";
import { DEFAULT_LAUNCHED_LENGTH, DEFAULT_TOKEN_LENGTH, LAUNCHED_LENGTHS, TOKEN_LENGTHS } from "./tokenLengths";
import { describeDefaultModel, useRunsModel } from "./useRunsModel";

interface Props {
  assistant: Assistant;
  onIssued: (kit: RunKit) => void;
  onCancel: () => void;
}

const ISSUING = "starting";

export function TokenForm({ assistant, onIssued, onCancel }: Props) {
  const [boards, setBoards] = useState<string[]>([ALL_BOARDS]);
  // null: all its assistant's add-ons.
  const [addons, setAddons] = useState<string[] | null>(null);
  const [launch, setLaunch] = useState(true);
  const [minutes, setMinutes] = useState(DEFAULT_LAUNCHED_LENGTH.minutes);
  const lengths = launch ? LAUNCHED_LENGTHS : TOKEN_LENGTHS;

  const pickWhere = (onLauncher: boolean) => {
    setLaunch(onLauncher);
    setMinutes((onLauncher ? DEFAULT_LAUNCHED_LENGTH : DEFAULT_TOKEN_LENGTH).minutes);
  };
  const [task, setTask] = useState("");
  const [model, setModel] = useState("");
  const runsModel = useRunsModel();
  const [status, setStatus] = useState("");

  const toggleBoard = (slug: string) => {
    const picked = boards.filter((one) => one !== ALL_BOARDS);
    const next = picked.includes(slug) ? picked.filter((one) => one !== slug) : [...picked, slug];
    setBoards(next.length ? next : [ALL_BOARDS]);
  };

  const toggleAddon = (name: string) => {
    const current = addons ?? [];
    const next = current.includes(name) ? current.filter((one) => one !== name) : [...current, name];
    setAddons(next.length ? next : null);
  };

  const issue = () => {
    setStatus(ISSUING);
    issueToken({ assistant: assistant.name, boards, minutes, task: task.trim(), model: model.trim(), launch, ...(addons ? { addons } : {}) })
      .then(onIssued)
      .catch((error) => setStatus(error instanceof Error ? error.message : String(error)));
  };

  return (
    <form className="studio-form" onSubmit={(event) => (event.preventDefault(), issue())}>
      <p className="word-list" role="group" aria-label="where it runs">
        <span className="quiet">runs</span>
        <WordChoice label="on the launcher" active={launch} onPick={() => pickWhere(true)} />
        <WordChoice label="by hand (a token)" active={!launch} onPick={() => pickWhere(false)} />
      </p>
      <TextEditor rows={3} label="task" placeholder="its task this session (optional)" value={task} onChange={setTask} />
      <p className="word-list is-ovals" role="group" aria-label="boards it may reach">
        <span className="quiet">boards</span>
        <WordChoice
          label="all its boards"
          look="oval"
          active={boards[0] === ALL_BOARDS}
          onPick={() => setBoards([ALL_BOARDS])}
        />
        {assistant.boards.map((slug) => (
          <WordChoice
            key={slug}
            label={slug}
            look="oval"
            active={boards.includes(slug)}
            onPick={() => toggleBoard(slug)}
          />
        ))}
      </p>
      {assistant.addons.length > 0 && (
        <p className="word-list is-ovals" role="group" aria-label="add-ons it may use">
          <span className="quiet">add-ons</span>
          <WordChoice label="all its add-ons" look="oval" active={addons === null} onPick={() => setAddons(null)} />
          {assistant.addons.map((name) => (
            <WordChoice
              key={name}
              label={name}
              look="oval"
              active={!!addons?.includes(name)}
              onPick={() => toggleAddon(name)}
            />
          ))}
        </p>
      )}
      <label className="fact">
        <span className="fact-caption">{launch ? "model" : "model, if you run it in Pi"}</span>
        <ModelField
          id="run-model"
          label="the model for this run"
          value={model}
          placeholder={assistant.model ? `its own: ${assistant.model}` : describeDefaultModel(runsModel)}
          choices={runsModel?.choices ?? []}
          onType={setModel}
        />
      </label>
      <p className="word-list" role="group" aria-label="how long it lasts">
        <span className="quiet">lasts</span>
        {lengths.map((length) => (
          <WordChoice
            key={length.minutes}
            label={length.label}
            active={minutes === length.minutes}
            onPick={() => setMinutes(length.minutes)}
          />
        ))}
      </p>
      <p className="word-list studio-form-actions">
        <button type="submit" className="square is-primary" disabled={status === ISSUING}>
          {launch ? "start" : "issue token"}
        </button>
        <button type="button" className="square quiet" onClick={onCancel}>
          cancel
        </button>
        {status === ISSUING ? <LoadingWord>{status}</LoadingWord> : <span className="quiet">{status}</span>}
      </p>
    </form>
  );
}
