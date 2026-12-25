/**
 * AssistantLessons: the "lessons" frame of an assistant's page: what it has
 * learned about how to work here, in its own words, each with what taught it
 * that (linked to the run that saved it) and a word to forget it. The
 * assistant saves these itself, for its own later runs (the self-learning
 * skill); the owner only removes them, and says anything new in the manifest.
 *
 * Used by AssistantDetail, which shows it only when there is a lesson.
 */

import { useState } from "react";
import { Link } from "react-router-dom";
import { removeLesson } from "../../api/assistantsApi";
import { PageSection } from "../../components/PageSection";
import type { Assistant } from "../../types/assistant";
import { formatTimeAgo } from "../entries/formatTimeAgo";

interface Props {
  assistant: Assistant;
  onChanged: () => void;
}

export function AssistantLessons({ assistant, onChanged }: Props) {
  const [message, setMessage] = useState("");

  const forget = (id: string) =>
    removeLesson(assistant.name, id)
      .then(() => setMessage(""))
      .then(onChanged)
      .catch((error) => setMessage(error instanceof Error ? error.message : String(error)));

  return (
    <PageSection
      id="lessons"
      caption={`Lessons (${assistant.lessons.length}): what it told itself to do in later runs`}
      actions={message && <span className="quiet">{message}</span>}
    >
      <div className="setup-facts">
        {assistant.lessons.map((lesson) => (
          <div key={lesson.id} className="fact">
            <p>{lesson.text}</p>
            <span className="fact-note">{lesson.because}</span>
            <span className="fact-caption word-list">
              <Link to={`/studio/runs/${lesson.run_id}`}>saved {formatTimeAgo(lesson.saved_at)}</Link>
              <button type="button" className="square" onClick={() => forget(lesson.id)} aria-label={`forget: ${lesson.text}`}>
                forget
              </button>
            </span>
          </div>
        ))}
      </div>
    </PageSection>
  );
}
