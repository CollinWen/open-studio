/**
 * AssistantDetail ( /studio/assistants/<id> ): one assistant on one page,
 * under its name (StudioPage sets the name as the intro). The control band
 * holds what the owner does with it: start a run (on the launcher, or by
 * hand with a token), change it, pause or resume it; behind the caret,
 * remove it. Then, laid out like an entry's page, a narrow column of facts
 * that stays in view, with links to the page's parts (AssistantFacts),
 * beside its parts, each in a frame (FramedSection) with what acts on it:
 *
 *   now            paused, idle or its live runs, and what a change does to
 *                  them (AssistantNow)
 *   what it's for  its one line and manifest; "change"
 *   lead           whether it leads others (its lead grant), or who leads it
 *                  (AssistantLead)
 *   triggers       what starts a run for it on its own (TriggerList); a plus
 *   runs           its latest runs, live ones first, and a link to all
 *   comments       what it wrote lately, and a link to all
 *   AGENTS.md      what its next run gets, shown whole (AgentsMdView)
 *
 * An old address naming a part (?part=runs) scrolls to its frame.
 * Used by StudioPage, which loads the assistants, boards, add-ons and runs;
 * this loads the assistant's triggers and comments.
 */

import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { fetchTriggers, removeAssistant, updateAssistant } from "../../api/assistantsApi";
import { fetchComments } from "../../api/commentsApi";
import { ControlBand } from "../../components/ControlBand";
import { FramedSection } from "../../components/FramedSection";
import { Icon } from "../../components/Icon";
import { LabelRow } from "../../components/LabelRow";
import { MarkdownText } from "../../components/MarkdownText";
import { WordChoice } from "../../components/WordChoice";
import type { Addon } from "../../types/addon";
import type { Assistant, Trigger } from "../../types/assistant";
import type { Comment } from "../../types/comment";
import type { Board } from "../../types/entry";
import type { Run } from "../../types/run";
import { AgentsMdView } from "./AgentsMdView";
import { AssistantFacts } from "./AssistantFacts";
import { AssistantLead } from "./AssistantLead";
import { AssistantNow } from "./AssistantNow";
import { AssistantWindows } from "./AssistantWindows";
import { CommentList } from "./CommentList";
import { liveRunsOf } from "./describeAssistantNow";
import { isLive } from "./describeRunState";
import { RunList } from "./RunList";
import { TriggerList } from "./TriggerList";
import { useAssistantWindowParam } from "./useAssistantWindowParam";

// How many of its runs and comments its page shows; the rest are a link away.
const LATEST = 5;

interface Props {
  assistant: Assistant;
  assistants: Assistant[];
  boards: Board[];
  addons: Addon[];
  runs: Run[];
  onChanged: () => void;
}

export function AssistantDetail({ assistant, assistants, boards, addons, runs, onChanged }: Props) {
  const windows = useAssistantWindowParam();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [triggers, setTriggers] = useState<Trigger[]>([]);
  const [comments, setComments] = useState<Comment[] | null>(null);
  const [message, setMessage] = useState("");
  const itsRuns = runs.filter((run) => run.assistant_id === assistant.id);
  const live = liveRunsOf(assistant, runs);
  const liveFirst = [...itsRuns].sort((a, b) => Number(isLive(b)) - Number(isLive(a)));
  const name = encodeURIComponent(assistant.name);

  const loadTriggers = () => fetchTriggers(assistant.name).then(setTriggers).catch(() => setTriggers([]));
  useEffect(() => {
    loadTriggers();
    fetchComments({ assistant: assistant.name })
      .then(setComments)
      .catch(() => setComments([]));
  }, [assistant.name]);

  const part = params.get("part");
  useEffect(() => {
    if (part) document.getElementById(part)?.scrollIntoView();
  }, [part, comments]);

  const act = (action: () => Promise<unknown>, then: () => void = onChanged) =>
    action()
      .then(() => setMessage(""))
      .then(then)
      .catch((error) => setMessage(error instanceof Error ? error.message : String(error)));

  const remove = () =>
    window.confirm(`Remove ${assistant.name}? Its tokens stop working; what it added and wrote stays.`) &&
    act(
      () => removeAssistant(assistant.name),
      () => {
        onChanged();
        navigate("/studio/assistants");
      },
    );

  const change = (
    <button type="button" className="square quiet" onClick={() => windows.openAssistantEdit(assistant.name)}>
      change
    </button>
  );
  const triggersOn = triggers.filter((one) => one.active).length;

  return (
    <>
      <ControlBand
        label="Assistant"
        controls={
          <div className="browse-controls word-list">
            <button type="button" className="square is-primary" onClick={() => windows.openTokenIssue(assistant.name)} disabled={!assistant.active}>
              start a run
            </button>
            {change}
            <WordChoice
              label={assistant.active ? "pause" : "resume"}
              active={!assistant.active}
              onPick={() => act(() => updateAssistant(assistant.name, { active: !assistant.active }))}
            />
            {message && <span>{message}</span>}
          </div>
        }
        more={
          <p className="word-list">
            <button type="button" className="square quiet" onClick={remove}>
              remove
            </button>
          </p>
        }
      />
      <LabelRow wide>
        <div className="entry-layout">
          <AssistantFacts assistant={assistant} />
          <div className="entry-main">
            <FramedSection id="now" caption={assistant.active ? `Now (${live.length} running)` : "Now (paused)"}>
              <AssistantNow assistant={assistant} runs={itsRuns} live={live} />
            </FramedSection>

            <FramedSection id="manifest" caption="What it's for" actions={change}>
              {assistant.description && <p className="detail-lead">{assistant.description}</p>}
              {assistant.manifest ? (
                <MarkdownText text={assistant.manifest} />
              ) : (
                <p className="quiet">No manifest yet: change it to say what this assistant is for.</p>
              )}
            </FramedSection>

            <FramedSection
              id="lead"
              caption={assistant.led_by ? "Lead" : assistant.lead ? `Lead (of ${assistant.lead_boards.join(", ") || "no boards yet"})` : "Lead"}
            >
              <AssistantLead assistant={assistant} assistants={assistants} onChanged={onChanged} />
            </FramedSection>

            <FramedSection
              id="triggers"
              caption={`Triggers (${triggersOn} on)`}
              actions={
                <button type="button" className="square quiet" onClick={windows.openNewTrigger} aria-label="add a trigger">
                  <Icon name="plus" />
                </button>
              }
            >
              <TriggerList triggers={triggers} linkTo={(id) => `?trigger=${id}`} />
            </FramedSection>

            <FramedSection
              id="runs"
              caption={`Runs (${itsRuns.length})`}
              actions={
                itsRuns.length > LATEST && (
                  <Link to={`/studio/runs?assistant=${name}`} className="square quiet">
                    all {itsRuns.length}
                  </Link>
                )
              }
            >
              <RunList runs={liveFirst.slice(0, LATEST)} compact />
            </FramedSection>

            <FramedSection
              id="comments"
              caption={comments ? `Comments (${comments.length}${comments.length === 50 ? "+" : ""})` : "Comments"}
              actions={
                comments &&
                comments.length > LATEST && (
                  <Link to={`/studio/comments?show=all&assistant=${name}`} className="square quiet">
                    all
                  </Link>
                )
              }
            >
              {comments && (
                <CommentList comments={comments.slice(0, LATEST)} empty="It hasn't commented on anything yet." />
              )}
            </FramedSection>

            <AgentsMdView assistant={assistant.name} version={JSON.stringify(assistant)} />
          </div>
        </div>
      </LabelRow>
      <AssistantWindows
        assistants={assistants}
        boards={boards}
        addons={addons}
        onChanged={onChanged}
        pageAssistant={assistant}
        triggers={triggers}
        onTriggersChanged={loadTriggers}
      />
    </>
  );
}
