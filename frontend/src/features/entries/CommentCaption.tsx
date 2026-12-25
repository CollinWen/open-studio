/**
 * CommentCaption: the small caption over a comment (describeComment: who,
 * what, when), with the assistant who wrote it as a link to its page: pointed
 * at, a card says who that is (AssistantPeek), and the running wash is behind
 * its name while it's at work.
 *
 * Used by EntryComments and the studio's CommentList.
 */

import { Link } from "react-router-dom";
import type { Assistant } from "../../types/assistant";
import type { Comment } from "../../types/comment";
import type { Run } from "../../types/run";
import { AssistantPeek } from "./AssistantPeek";
import { assistantNow } from "./assistantNow";
import { commentAuthor, describeCommentAfterAuthor } from "./describeComment";

interface Props {
  comment: Comment;
  assistants: Assistant[];
  runs: Run[];
}

export function CommentCaption({ comment, assistants, runs }: Props) {
  const name = commentAuthor(comment.author);
  const assistant = comment.author === "owner" ? undefined : assistants.find((one) => one.name === name);
  const running = assistant && assistantNow(assistant, runs).phase === "running";
  return (
    <>
      {assistant ? (
        <AssistantPeek assistant={assistant} assistants={assistants} runs={runs}>
          <Link to={`/studio/assistants/${assistant.id}`} className={running ? "comment-author is-running" : "comment-author"}>
            {name}
          </Link>
        </AssistantPeek>
      ) : (
        name
      )}
      {` · ${describeCommentAfterAuthor(comment)}`}
    </>
  );
}
