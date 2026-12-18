/**
 * AddonGuideEditor: an add-on's guide, to write in a TextEditor: what it
 * is, what it's for, how it works and what to watch, written as it goes
 * into the AGENTS.md of every run that has it. Above the text, what provides
 * it and the account it acts as; for a github add-on, the repositories its
 * runs reach, to change. "save", a solid ink square, keeps both. How
 * one assistant in particular should use it is written in that assistant's window
 * instead.
 *
 * Used by AddonManager, in a PaperWindow; a Composio add-on's tools are
 * listed under it (AddonToolList).
 */

import { useState } from "react";
import { updateAddon } from "../../api/addonsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { TextEditor } from "../../components/TextEditor";
import type { Addon } from "../../types/addon";
import { describeRepositories, readRepositories } from "./repositoryList";

interface Props {
  addon: Addon;
  onSaved: () => void;
  onCancel: () => void;
}

const SAVING = "saving";

export function AddonGuideEditor({ addon, onSaved, onCancel }: Props) {
  const [guide, setGuide] = useState(addon.guide);
  const [repositoryText, setRepositoryText] = useState(addon.repositories.join(", "));
  const [status, setStatus] = useState("");
  const isGithub = addon.kind === "sandbox" && addon.service === "github";
  const { repositories, notRepositories } = readRepositories(repositoryText);
  const provider =
    addon.kind === "sandbox"
      ? `the sandbox's ${addon.service}`
      : `Composio's ${addon.service}, ${addon.account ? `as ${addon.account}` : "not connected yet"}`;

  const save = () => {
    setStatus(SAVING);
    updateAddon(addon.name, isGithub ? { guide, repositories } : { guide })
      .then(onSaved)
      .catch((error) => setStatus(error instanceof Error ? error.message : String(error)));
  };

  return (
    <form className="studio-form" onSubmit={(event) => (event.preventDefault(), save())}>
      <p className="quiet">
        {addon.name}: {provider}.
      </p>
      {isGithub && (
        <>
          <input
            aria-label="repositories it reaches"
            placeholder="repositories it reaches (owner/name, …)"
            value={repositoryText}
            onChange={(e) => setRepositoryText(e.target.value)}
          />
          <p className="quiet">{describeRepositories(notRepositories)}</p>
        </>
      )}
      <TextEditor
        rows={8}
        label="its guide"
        placeholder="**What it is:** … **Use it for:** … **How it works:** … **Watch:** …"
        value={guide}
        onChange={setGuide}
      />
      <p className="word-list studio-form-actions">
        <button type="submit" className="square is-primary" disabled={status === SAVING || notRepositories.length > 0}>
          save
        </button>
        <button type="button" className="square quiet" onClick={onCancel}>
          cancel
        </button>
        {status === SAVING ? <LoadingWord>{status}</LoadingWord> : <span className="quiet">{status}</span>}
      </p>
    </form>
  );
}
