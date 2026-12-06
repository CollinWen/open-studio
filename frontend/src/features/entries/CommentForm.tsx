/**
 * CommentForm: the owner's field for writing on an entry's thread: a
 * TextEditor and its main button ("comment", or "reply" under a comment).
 * ⌘/Ctrl Enter sends it too. Clears itself once sent. Typing "@" offers the
 * active assistants, so a comment can address one: a mention, which may
 * start a run for it.
 *
 * Used by EntryComments, once at the foot of the thread and under any
 * comment being replied to.
 */

import { useEffect, useState, type FormEvent } from "react";
import { fetchAssistants } from "../../api/assistantsApi";
import { addComment } from "../../api/commentsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { TextEditor } from "../../components/TextEditor";

interface Props {
  entryId: string;
  /** The comment this answers; leave out to start a thread. */
  replyTo?: string;
  onSent: () => void;
  onCancel?: () => void;
}

export function CommentForm({ entryId, replyTo, onSent, onCancel }: Props) {
  const [names, setNames] = useState<string[]>([]);
  useEffect(() => {
    fetchAssistants()
      .then((assistants) => setNames(assistants.filter((assistant) => assistant.active).map((assistant) => assistant.name)))
      .catch(() => setNames([]));
  }, []);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState("");

  async function send(event: FormEvent) {
    event.preventDefault();
    if (!text.trim()) return;
    setSending(true);
    try {
      await addComment({ entry_id: entryId, text: text.trim(), reply_to: replyTo ?? null });
      setText("");
      setMessage("");
      onSent();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : String(error));
    } finally {
      setSending(false);
    }
  }

  return (
    <form className="studio-form comment-form" onSubmit={send}>
      <TextEditor
        value={text}
        onChange={setText}
        rows={2}
        mentions={names}
        autoFocus={replyTo !== undefined}
        placeholder={replyTo ? "your answer" : "a comment, for you and the assistants"}
      />
      <p className="word-list">
        <button type="submit" className="square is-primary" disabled={sending || !text.trim()}>
          {replyTo ? "reply" : "comment"}
        </button>
        {onCancel && (
          <button type="button" className="square quiet" onClick={onCancel}>
            cancel
          </button>
        )}
        {sending && <LoadingWord />}
        {message && <span>{message}</span>}
      </p>
    </form>
  );
}
