/**
 * AgentsMdView: one assistant's AGENTS.md, as its next run will get it, from
 * its settings as saved: what it's for, each add-on with its guide and the
 * owner's instructions for it, its skills, its boards, and how to reach
 * the studio. The plain way to check what an assistant has and has been told,
 * with "copy".
 *
 * Used by AssistantDetail: the last frame of an assistant's page, shown whole
 * and set as markdown, with "copy" (the plain file), read again whenever its settings change (`version`). The file is
 * written by the backend (backend/app/features/assistants/agents_md.py), the
 * same one the run's sandbox setup writes.
 */

import { useEffect, useState } from "react";
import { fetchAgentsMd } from "../../api/assistantsApi";
import { CopyButton } from "../../components/CopyButton";
import { FramedSection } from "../../components/FramedSection";
import { LoadingWord } from "../../components/LoadingWord";
import { MarkdownText } from "../../components/MarkdownText";

interface Props {
  assistant: string;
  /** Anything that changes when its settings do, so the file is read again. */
  version: string;
}

export function AgentsMdView({ assistant, version }: Props) {
  const [text, setText] = useState<string | null>(null);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    fetchAgentsMd(assistant)
      .then(setText)
      .catch((error) => setProblem(error instanceof Error ? error.message : String(error)));
  }, [assistant, version]);

  return (
    <FramedSection
      id="agents-md"
      caption="AGENTS.md: what its next run gets"
      actions={text !== null && <CopyButton text={text} label="copy" />}
    >
      <div>
        {problem && <p className="quiet">{problem}</p>}
        {text === null && !problem && <LoadingWord>reading</LoadingWord>}
        {text !== null && <MarkdownText text={text} />}
      </div>
    </FramedSection>
  );
}
