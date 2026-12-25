/**
 * MentionTag: an "@name" in a comment or a run's note, drawn so it stands
 * out from the words around it: in the accent, a link to the assistant's
 * own page (/studio/assistants/<id>), with the running wash behind it while
 * that assistant is at work. Pointed at, a card says who it is
 * (AssistantPeek), so you can tell without leaving the thread. "@owner" is
 * marked the same but goes nowhere (it's you). A name that's no assistant
 * stays plain text.
 *
 * Given to PlainText (its renderMention) by EntryComments and RunDetail,
 * with the assistants and runs from useAssistantDirectory. Looks: .mention-tag
 * in styles/comments.css.
 */

import { Link } from "react-router-dom";
import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { AssistantPeek } from "./AssistantPeek";
import { assistantNow } from "./assistantNow";

interface Props {
  name: string;
  assistants: Assistant[];
  runs: Run[];
}

export function MentionTag({ name, assistants, runs }: Props) {
  if (name === "owner") return <span className="mention-tag" title="you">@owner</span>;
  const assistant = assistants.find((candidate) => candidate.name === name);
  if (!assistant) return <>@{name}</>;
  const running = assistantNow(assistant, runs).phase === "running";
  return (
    <AssistantPeek assistant={assistant} assistants={assistants} runs={runs}>
      <Link to={`/studio/assistants/${assistant.id}`} className={running ? "mention-tag is-running" : "mention-tag"}>
        @{name}
      </Link>
    </AssistantPeek>
  );
}
