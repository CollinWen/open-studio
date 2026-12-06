/**
 * AssistantManifest: the "manifest" frame of an assistant's page: its
 * standing job, in the owner's words, written into every run's prompt. The
 * one long text on the page, edited right here in a TextEditor and saved
 * when you leave it (a quiet "saving", then "saved", beside the caption).
 * While it's empty, the outline a manifest follows is offered.
 *
 * Used by AssistantDetail. Everything else it's set up with is in its setup
 * (AssistantSetup).
 */

import { useState } from "react";
import { updateAssistant } from "../../api/assistantsApi";
import { FramedSection } from "../../components/FramedSection";
import { LoadingWord } from "../../components/LoadingWord";
import { TextEditor } from "../../components/TextEditor";
import type { Assistant } from "../../types/assistant";
import { MANIFEST_OUTLINE } from "./AssistantForm";

interface Props {
  assistant: Assistant;
  onChanged: () => void;
}

export function AssistantManifest({ assistant, onChanged }: Props) {
  const [manifest, setManifest] = useState(assistant.manifest);
  const [status, setStatus] = useState("");

  const save = () => {
    if (manifest.trim() === assistant.manifest) return;
    setStatus("saving");
    updateAssistant(assistant.name, { manifest: manifest.trim() })
      .then(() => setStatus("saved"))
      .then(onChanged)
      .catch((error) => setStatus(error instanceof Error ? error.message : String(error)));
  };

  return (
    <FramedSection
      id="manifest"
      caption="Manifest: its standing job, in every run's prompt"
      actions={status === "saving" ? <LoadingWord>saving</LoadingWord> : status && <span className="quiet">{status}</span>}
    >
      <TextEditor
        rows={7}
        label="manifest"
        placeholder={MANIFEST_OUTLINE}
        value={manifest}
        onChange={(text) => (setManifest(text), setStatus(""))}
        onBlur={save}
      />
    </FramedSection>
  );
}
