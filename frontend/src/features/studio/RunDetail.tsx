/**
 * RunDetail ( /studio/runs/<id> ): one run, laid out like an entry's page
 * under its name (StudioPage sets "assistant · when it started" as the intro).
 * The control band links to its assistant's page and, when the assistant left one,
 * to its harness's own session to watch how it worked (the assistant sets that
 * link, so the site it goes to is written beside it), and deletes the run
 * (DeleteChoice: keeping what it added, or deleting that too; a live run is
 * stopped first). Then a narrow column
 * of facts (assistant, id, who started it, state, its status while live, when it started and ends,
 * boards, add-ons, and where its sandbox was started) beside a wide one to
 * read: its task (the owner's note, or what set it off), the assistant's summary,
 * then the plans it wrote,
 * oldest first, each @mention in them a MentionTag. Under them, every add-on call it made through
 * the studio, with approve and decline for any waiting on you (AddonCallList), the entries it
 * added and its comments (CommentList).
 *
 * Used by StudioPage, which loads the runs and the entries (for the titles
 * of what it added); this loads its plans and comments.
 */

import { useEffect, useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import { fetchComments } from "../../api/commentsApi";
import { deleteRun, fetchRunNotes } from "../../api/runsApi";
import { ControlBand } from "../../components/ControlBand";
import { LabelRow } from "../../components/LabelRow";
import { PlainText } from "../../components/PlainText";
import type { Comment } from "../../types/comment";
import type { Entry } from "../../types/entry";
import { ALL_BOARDS, type Run, type RunNote } from "../../types/run";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { MentionTag } from "../entries/MentionTag";
import { useAssistantDirectory } from "../entries/useAssistantDirectory";
import { describeRunState, isLive } from "./describeRunState";
import { formatMoment } from "./formatRunName";
import { linkSite } from "./linkSite";
import { AddonCallList } from "./AddonCallList";
import { CommentList } from "./CommentList";
import { DeleteChoice } from "./DeleteChoice";

/** "you", or the trigger that started it and how many hand-offs deep it is. */
function describeStarter(run: Run) {
  if (!run.started_by.startsWith("trigger:")) return run.started_by === "owner" ? "you" : run.started_by;
  const what = { "trigger:entry": "a new entry", "trigger:schedule": "its schedule" }[run.started_by] ?? "a mention";
  return `${what} (a trigger, hand-off ${run.depth})`;
}

interface Props {
  run: Run;
  entries: Entry[];
  /** Called once the run has been deleted, before going back to the runs. */
  onDeleted: () => void;
}

export function RunDetail({ run, entries, onDeleted }: Props) {
  const navigate = useNavigate();
  const [notes, setNotes] = useState<RunNote[]>([]);
  const [comments, setComments] = useState<Comment[] | null>(null);
  const assistants = useAssistantDirectory();
  const drawMention = (name: string) => <MentionTag name={name} assistants={assistants} />;
  const added = run.added.map((id) => entries.find((entry) => entry.id === id) ?? { id, title: id, kind: "" });

  useEffect(() => {
    fetchRunNotes({ run: run.id }).then(setNotes).catch(console.error);
    fetchComments({ run: run.id })
      .then(setComments)
      .catch(() => setComments([]));
  }, [run.id]);

  const remove = (withWhatItAdded: boolean) => () =>
    deleteRun(run.id, withWhatItAdded).then(() => {
      onDeleted();
      navigate("/studio/runs", { replace: true });
    });
  const addedSomething = run.added.length > 0 || run.comments > 0;

  const facts: [string, ReactNode][] = [
    [
      "Assistant",
      <Link to={`/studio/assistants/${run.assistant_id}`}>{run.assistant}</Link>,
    ],
    ["Run", run.id],
    ["Started by", describeStarter(run)],
    ["State", describeRunState(run)],
    ...(isLive(run) ? [["Doing now", run.status || <span className="quiet">no status yet</span>] as [string, ReactNode]] : []),
    ["Started", formatMoment(run.created_at)],
    [isLive(run) ? "Ends" : "Ended", formatMoment(run.finished_at ?? run.expires_at)],
    ["Boards", run.boards[0] === ALL_BOARDS ? "all its assistant's boards" : run.boards.join(", ")],
    ["Add-ons", run.addons.join(", ") || "none"],
    ...(run.launched_on ? [["Sandbox", run.launched_on] as [string, ReactNode]] : []),
  ];

  return (
    <>
      <ControlBand
        label="Run"
        controls={
          <div className="browse-controls word-list">
            <Link to={`/studio/assistants/${run.assistant_id}`} className="square quiet">
              {run.assistant}'s page
            </Link>
            {run.session_url ? (
              <>
                <a href={run.session_url} target="_blank" rel="noreferrer" className="square quiet">
                  watch its session
                </a>
                <span className="quiet">{linkSite(run.session_url)}</span>
              </>
            ) : (
              <span className="quiet">no session link left</span>
            )}
            <DeleteChoice
              question={isLive(run) ? "Stop and delete this run?" : "Delete this run?"}
              options={
                addedSomething
                  ? [
                      { label: "keep what it added", onPick: remove(false) },
                      { label: "delete what it added too", onPick: remove(true) },
                    ]
                  : [{ label: "delete it", onPick: remove(false) }]
              }
            />
          </div>
        }
      />
      <LabelRow wide>
        <div className="entry-layout">
          <aside className="entry-aside">
            <dl className="fact-list">
              {facts.map(([label, value]) => (
                <div key={label}>
                  <dt>{label}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
          </aside>
          <div className="entry-main">
            {run.task && <PlainText text={run.task} className="detail-lead" renderMention={drawMention} />}
            {run.summary ? (
              <PlainText text={run.summary} className="detail-lead" renderMention={drawMention} />
            ) : (
              <p className="quiet">No summary yet: the assistant leaves one when it finishes.</p>
            )}
            {notes.length > 0 && (
              <ol className="comment-thread">
                {[...notes].reverse().map((note) => (
                  <li key={note.id} className="comment">
                    <p className="comment-caption">
                      {[note.type, note.board && `on ${note.board}`, formatTimeAgo(note.created_at)].filter(Boolean).join(" · ")}
                    </p>
                    <PlainText text={note.text} className="comment-text" renderMention={drawMention} />
                  </li>
                ))}
              </ol>
            )}
          </div>
        </div>
      </LabelRow>
      <LabelRow rule="single" label="Add-on calls">
        <AddonCallList run={run.id} live={isLive(run)} />
      </LabelRow>
      <LabelRow rule="single" label={`Entries it added (${added.length})`}>
        {added.length === 0 && <p className="quiet">None.</p>}
        <div className="related-list">
          {added.map((entry) => (
            <Link key={entry.id} to={`/entry/${entry.id}`} className="related-line">
              <span className="related-title">{entry.title}</span>
              <span className="quiet">{entry.kind}</span>
            </Link>
          ))}
        </div>
      </LabelRow>
      <LabelRow rule="single" label={comments ? `Comments (${comments.length})` : "Comments"}>
        {comments && <CommentList comments={comments} empty="None." />}
      </LabelRow>
    </>
  );
}
