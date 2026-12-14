/**
 * AssistantManifest: the "manifest" frame of an assistant's page: its
 * standing job, in the owner's words, written into every run's prompt. The
 * one long text on the page, edited right here in a TextEditor and saved
 * when you leave it (a quiet "saving", then "saved", beside the caption).
 * While it's empty, the outline a manifest follows is offered. The studio's
 * lists hold assistants without their manifests, so this reads its own:
 * until it's in, the editor keeps its size, empty and not typed in, with a
 * quiet "reading" beside the caption, so nothing under it moves when the
 * manifest arrives; nothing can be saved before then.
 *
 * Used by AssistantDetail. Everything else it's set up with is in its setup
 * (AssistantSetup).
 */

import { useEffect, useState } from "react";
import { fetchManifest, updateAssistant } from "../../api/assistantsApi";
import { PageSection } from "../../components/PageSection";
import { LoadingWord } from "../../components/LoadingWord";
import { TextEditor } from "../../components/TextEditor";
import type { Assistant } from "../../types/assistant";
import { MANIFEST_OUTLINE } from "./AssistantForm";

interface Props {
  assistant: Assistant;
  onChanged: () => void;
}

export function AssistantManifest({ assistant, onChanged }: Props) {
  // The manifest as last read or saved; null until it's been read.
  const [kept, setKept] = useState<string | null>(null);
  const [manifest, setManifest] = useState("");
  const [status, setStatus] = useState("");

  useEffect(() => {
    let current = true;
    setKept(null);
    setManifest("");
    fetchManifest(assistant.name)
      .then((text) => {
        if (!current) return;
        setKept(text);
        setManifest(text);
      })
      .catch((error) => current && setStatus(error instanceof Error ? error.message : String(error)));
    return () => {
      current = false;
    };
  }, [assistant.name]);

  const save = () => {
    const text = manifest.trim();
    if (kept === null || text === kept) return;
    setStatus("saving");
    updateAssistant(assistant.name, { manifest: text })
      .then(() => (setKept(text), setStatus("saved")))
      .then(onChanged)
      .catch((error) => setStatus(error instanceof Error ? error.message : String(error)));
  };

  return (
    <PageSection
      id="manifest"
      caption="Manifest: its standing job, in every run's prompt"
      actions={
        status === "saving" ? (
          <LoadingWord>saving</LoadingWord>
        ) : status ? (
          <span className="quiet">{status}</span>
        ) : (
          kept === null && <LoadingWord>reading</LoadingWord>
        )
      }
    >
      <TextEditor
        rows={7}
        label="manifest"
        // No outline while reading, so an empty field never looks like an empty manifest.
        placeholder={kept === null ? undefined : MANIFEST_OUTLINE}
        readOnly={kept === null}
        value={manifest}
        onChange={(text) => (setManifest(text), setStatus(""))}
        onBlur={save}
      />
    </PageSection>
  );
}
