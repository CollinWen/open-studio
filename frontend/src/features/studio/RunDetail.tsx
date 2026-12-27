/**
 * RunDetail ( /studio/runs/<id> ): one run, laid out like an entry's page
 * under its name (StudioPage sets "assistant · when it started" as the intro).
 * The control band opens its log (the studio's copy, shown only when asked for,
 * at #log), links to its sandbox on Fly, where the logs come from, and, when the assistant left one,
 * to its harness's own session to watch how it worked (the assistant sets that
 * link, so the site it goes to is written beside it), and deletes the run
 * (DeleteChoice: keeping what it added, or deleting that too; a live run is
 * stopped first). Then a narrow column
 * of facts (assistant, id, who started it, state, its status while live, when it started and ends,
 * boards, add-ons, and where its sandbox was started) beside a wide one to
 * read: how it stands with what it's doing now or its summary, its task
 * (the owner's note, or what set it off), then the plans it wrote,
 * oldest first, each @mention in them a MentionTag. Under them, its log
 * (RunLogView) if it's open, the
 * entries it added and its comments (CommentList).
 *
 * Used by StudioPage, which loads the runs; this loads its plans and
 * comments, and names the entries it added (useRunEntries: from the studio's
 * entries if they're in, else one by one).
 */

import { useEffect, useState, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { fetchComments } from "../../api/commentsApi";
import { deleteRun, fetchRunNotes } from "../../api/runsApi";
import { ControlBand } from "../../components/ControlBand";
import { LabelRow } from "../../components/LabelRow";
import { LoadingWord } from "../../components/LoadingWord";
import { PlainText } from "../../components/PlainText";
import type { Comment } from "../../types/comment";
import type { Entry } from "../../types/entry";
import { ALL_BOARDS, type Run, type RunNote } from "../../types/run";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { MentionTag } from "../entries/MentionTag";
import { useAssistantDirectory } from "../entries/useAssistantDirectory";
import { AssistantTag } from "../entries/AssistantTag";
import { describeRunLength, describeRunMoment, isLive, runPhase } from "../entries/runPhase";
import { useRunsNow } from "../entries/runsNow";
import { RunStateMark } from "../entries/RunStateMark";
import { describeStarter } from "./describeStarter";
import { formatMoment } from "./formatRunName";
import { linkSite } from "./linkSite";
import { CommentList } from "./CommentList";
import { DeleteChoice } from "./DeleteChoice";
import { RunLogView } from "./RunLogView";
import { useRunEntries } from "./useRunEntries";

interface Props {
  run: Run;
  /** The studio's entries, if they've arrived: the run's added ones are named from them. */
  entries: Entry[] | null;
  /** Called once the run has been deleted, before going back to the runs. */
  onDeleted: () => void;
}

export function RunDetail({ run, entries, onDeleted }: Props) {
  const navigate = useNavigate();
  const logOpen = useLocation().hash === "#log";
  const [notes, setNotes] = useState<RunNote[]>([]);
  const [comments, setComments] = useState<Comment[] | null>(null);
  const assistants = useAssistantDirectory();
  const runs = useRunsNow({ on: true }) ?? [];
  const assistant = assistants.find((one) => one.id === run.assistant_id);
  const drawMention = (name: string) => <MentionTag name={name} assistants={assistants} runs={runs} />;
  const added = useRunEntries(run.added, entries);

  useEffect(() => {
    fetchRunNotes({ run: run.id }).then(setNotes).catch(console.error);
    fetchComments({ run: run.id })
      .then(setComments)
      .catch(() => setComments([]));
    // Again when it has written more, while it's going.
  }, [run.id, run.plans, run.comments]);

  const remove = (withWhatItAdded: boolean) => () =>
    deleteRun(run.id, withWhatItAdded).then(() => {
      onDeleted();
      navigate("/studio/runs", { replace: true });
    });
  const addedSomething = run.added.length > 0 || run.comments > 0;

  const facts: [string, ReactNode][] = [
    [
      "Assistant",
      assistant ? <AssistantTag assistant={assistant} assistants={assistants} runs={runs} /> : run.assistant,
    ],
    ["Run", run.id],
    ["Started by", run.depth ? `${describeStarter(run)} (hand-off ${run.depth})` : describeStarter(run)],
    ["Started", formatMoment(run.created_at)],
    [isLive(run) ? "Ends" : "Ended", formatMoment(run.finished_at ?? run.expires_at)],
    ["Time", describeRunLength(run) || "never started"],
    ["Boards", run.boards[0] === ALL_BOARDS ? "all its assistant's boards" : run.boards.join(", ")],
    ["Add-ons", run.addons.join(", ") || "none"],
    ...(run.model ? [["Model", run.launched_on ? run.model : `${run.model}, if it runs in Pi`] as [string, ReactNode]] : []),
    ...(run.launched_on ? [["Sandbox", run.launched_on] as [string, ReactNode]] : []),
  ];

  return (
    <>
      <ControlBand
        label="Run"
        controls={
          <div className="browse-controls word-list">
            <Link to={{ hash: logOpen ? "" : "log" }} className="square quiet">
              {logOpen ? "hide log" : "log"}
            </Link>
            {run.sandbox_page && (
              <a href={run.sandbox_page} target="_blank" rel="noreferrer" className="square quiet">
                logs on Fly
              </a>
            )}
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
            <div className="fact">
              <span>
                <RunStateMark phase={runPhase(run)} /> <span className="quiet">{describeRunMoment(run)}</span>
              </span>
              {run.summary || run.status ? (
                <PlainText text={run.summary || run.status} className="detail-lead" renderMention={drawMention} />
              ) : (
                <p className="quiet">{isLive(run) ? "It hasn't said what it's doing yet." : "It left no summary."}</p>
              )}
            </div>
            {run.task && (
              <div className="fact">
                <span className="fact-caption">asked</span>
                <PlainText text={run.task} className="detail-lead" renderMention={drawMention} />
              </div>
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
      {logOpen && (
        <LabelRow rule="single" label="Log">
          <RunLogView run={run} />
        </LabelRow>
      )}
      <LabelRow rule="single" label={`Entries it added (${added.length})`}>
        {added.length === 0 && <p className="quiet">None.</p>}
        <div className="related-list">
          {added.map((entry) => (
            <Link key={entry.id} to={`/entry/${entry.id}`} className="related-line">
              <span className="related-title">{entry.reading ? <LoadingWord>reading</LoadingWord> : entry.title}</span>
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
