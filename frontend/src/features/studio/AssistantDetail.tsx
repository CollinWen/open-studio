/**
 * AssistantDetail ( /studio/assistants/<id> ): one assistant, laid out like an entry's
 * page under its name (StudioPage sets the name as the intro). The control
 * band holds what the owner does with it: start a run (on the launcher, or
 * by hand with a token), change it, pause or resume it; behind the caret,
 * read its AGENTS.md or remove it (each opens a window, AssistantWindows). Then
 * its parts, each with its own address (?part=):
 *
 *   about     a narrow column of facts (its id, what it's doing now from its
 *             live runs, how many are running, its last run, when it was last
 *             seen, its boards, add-ons and skills) beside what it's for and
 *             its manifest
 *   triggers  what starts a run for it on its own, and how it should respond
 *             (TriggerList; a plus adds one)
 *   runs      its runs, live ones first (RunList)
 *   comments  what it wrote on entries (CommentList)
 *
 * Used by StudioPage, which loads the assistants, boards, add-ons and runs;
 * this loads the assistant's triggers and comments.
 */

import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { fetchTriggers, removeAssistant, updateAssistant } from "../../api/assistantsApi";
import { fetchComments } from "../../api/commentsApi";
import { ControlBand } from "../../components/ControlBand";
import { Icon } from "../../components/Icon";
import { LabelRow } from "../../components/LabelRow";
import { WordChoice } from "../../components/WordChoice";
import type { Addon } from "../../types/addon";
import type { Assistant, Trigger } from "../../types/assistant";
import type { Comment } from "../../types/comment";
import type { Board } from "../../types/entry";
import type { Run } from "../../types/run";
import { AssistantAbout } from "./AssistantAbout";
import { AssistantWindows } from "./AssistantWindows";
import { CommentList } from "./CommentList";
import { liveRunsOf } from "./describeAssistantNow";
import { isLive } from "./describeRunState";
import { RunList } from "./RunList";
import { TriggerList } from "./TriggerList";
import { useAssistantWindowParam } from "./useAssistantWindowParam";

const PARTS = ["about", "triggers", "runs", "comments"] as const;
type Part = (typeof PARTS)[number];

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
  const { pathname } = useLocation();
  const [params] = useSearchParams();
  const asked = params.get("part") as Part | null;
  const part: Part = asked && PARTS.includes(asked) ? asked : "about";
  const [triggers, setTriggers] = useState<Trigger[]>([]);
  const [comments, setComments] = useState<Comment[] | null>(null);
  const [message, setMessage] = useState("");
  const itsRuns = runs.filter((run) => run.assistant_id === assistant.id);
  const live = liveRunsOf(assistant, runs);

  const loadTriggers = () => fetchTriggers(assistant.name).then(setTriggers).catch(() => setTriggers([]));
  useEffect(() => {
    loadTriggers();
    fetchComments({ assistant: assistant.name })
      .then(setComments)
      .catch(() => setComments([]));
  }, [assistant.name]);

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

  const counts: Record<Part, string> = {
    about: "",
    triggers: triggers.length ? ` (${triggers.filter((one) => one.active).length} on)` : "",
    runs: ` (${live.length ? `${live.length} running · ` : ""}${itsRuns.length})`,
    comments: comments ? ` (${comments.length}${comments.length === 50 ? "+" : ""})` : "",
  };
  const partPath = (one: Part) => (one === "about" ? pathname : `${pathname}?part=${one}`);
  const liveFirst = [...itsRuns].sort((a, b) => Number(isLive(b)) - Number(isLive(a)));

  return (
    <>
      <ControlBand
        label="Assistant"
        controls={
          <div className="browse-controls word-list">
            <button type="button" className="square is-primary" onClick={() => windows.openTokenIssue(assistant.name)} disabled={!assistant.active}>
              start a run
            </button>
            <button type="button" className="square quiet" onClick={() => windows.openAssistantEdit(assistant.name)}>
              change
            </button>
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
            <button type="button" className="square quiet" onClick={() => windows.openAgentsMd(assistant.name)}>
              AGENTS.md
            </button>
            <button type="button" className="square quiet" onClick={remove}>
              remove
            </button>
          </p>
        }
      />
      <LabelRow wide>
        <nav className="word-list detail-parts" aria-label={`${assistant.name}'s parts`}>
          {PARTS.map((one) => (
            <Link key={one} to={partPath(one)} className={one === part ? "square is-current" : "square quiet"}>
              {one}
              <span className="section-count">{counts[one]}</span>
            </Link>
          ))}
          {part === "triggers" && (
            <button type="button" className="square quiet" onClick={windows.openNewTrigger} aria-label="add a trigger">
              <Icon name="plus" />
            </button>
          )}
        </nav>
      </LabelRow>
      {part === "about" && <AssistantAbout assistant={assistant} runs={itsRuns} live={live} />}
      {part === "triggers" && (
        <LabelRow wide>
          <TriggerList triggers={triggers} linkTo={(id) => `${pathname}?part=triggers&trigger=${id}`} />
        </LabelRow>
      )}
      {part === "runs" && (
        <LabelRow wide>
          <RunList runs={liveFirst} compact />
        </LabelRow>
      )}
      {part === "comments" && (
        <LabelRow wide>
          {comments && <CommentList comments={comments} empty="It hasn't commented on anything yet." />}
          {comments && comments.length === 50 && (
            <p className="detail-more">
              <Link to={`/studio/comments?show=all&assistant=${encodeURIComponent(assistant.name)}`}>all its comments</Link>
            </p>
          )}
        </LabelRow>
      )}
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
