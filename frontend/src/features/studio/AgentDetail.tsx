/**
 * AgentDetail ( /studio/agents/<id> ): one agent, laid out like an entry's
 * page under its name (StudioPage sets the name as the intro). The control
 * band holds what the owner does with it: start a run (on the launcher, or
 * by hand with a token), change it, pause or resume it; behind the caret,
 * read its AGENTS.md or remove it (each opens a window, AgentWindows). Then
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
 * Used by StudioPage, which loads the agents, boards, add-ons and runs;
 * this loads the agent's triggers and comments.
 */

import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { fetchTriggers, removeAgent, updateAgent } from "../../api/agentsApi";
import { fetchComments } from "../../api/commentsApi";
import { ControlBand } from "../../components/ControlBand";
import { Icon } from "../../components/Icon";
import { LabelRow } from "../../components/LabelRow";
import { WordChoice } from "../../components/WordChoice";
import type { Addon } from "../../types/addon";
import type { Agent, Trigger } from "../../types/agent";
import type { Comment } from "../../types/comment";
import type { Board } from "../../types/entry";
import type { Run } from "../../types/run";
import { AgentAbout } from "./AgentAbout";
import { AgentWindows } from "./AgentWindows";
import { CommentList } from "./CommentList";
import { liveRunsOf } from "./describeAgentNow";
import { isLive } from "./describeRunState";
import { RunList } from "./RunList";
import { TriggerList } from "./TriggerList";
import { useAgentWindowParam } from "./useAgentWindowParam";

const PARTS = ["about", "triggers", "runs", "comments"] as const;
type Part = (typeof PARTS)[number];

interface Props {
  agent: Agent;
  agents: Agent[];
  boards: Board[];
  addons: Addon[];
  runs: Run[];
  onChanged: () => void;
}

export function AgentDetail({ agent, agents, boards, addons, runs, onChanged }: Props) {
  const windows = useAgentWindowParam();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [params] = useSearchParams();
  const asked = params.get("part") as Part | null;
  const part: Part = asked && PARTS.includes(asked) ? asked : "about";
  const [triggers, setTriggers] = useState<Trigger[]>([]);
  const [comments, setComments] = useState<Comment[] | null>(null);
  const [message, setMessage] = useState("");
  const itsRuns = runs.filter((run) => run.agent_id === agent.id);
  const live = liveRunsOf(agent, runs);

  const loadTriggers = () => fetchTriggers(agent.name).then(setTriggers).catch(() => setTriggers([]));
  useEffect(() => {
    loadTriggers();
    fetchComments({ agent: agent.name })
      .then(setComments)
      .catch(() => setComments([]));
  }, [agent.name]);

  const act = (action: () => Promise<unknown>, then: () => void = onChanged) =>
    action()
      .then(() => setMessage(""))
      .then(then)
      .catch((error) => setMessage(error instanceof Error ? error.message : String(error)));

  const remove = () =>
    window.confirm(`Remove ${agent.name}? Its tokens stop working; what it added and wrote stays.`) &&
    act(
      () => removeAgent(agent.name),
      () => {
        onChanged();
        navigate("/studio/agents");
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
        label="Agent"
        controls={
          <div className="browse-controls word-list">
            <button type="button" className="square is-primary" onClick={() => windows.openTokenIssue(agent.name)} disabled={!agent.active}>
              start a run
            </button>
            <button type="button" className="square quiet" onClick={() => windows.openAgentEdit(agent.name)}>
              change
            </button>
            <WordChoice
              label={agent.active ? "pause" : "resume"}
              active={!agent.active}
              onPick={() => act(() => updateAgent(agent.name, { active: !agent.active }))}
            />
            {message && <span>{message}</span>}
          </div>
        }
        more={
          <p className="word-list">
            <button type="button" className="square quiet" onClick={() => windows.openAgentsMd(agent.name)}>
              AGENTS.md
            </button>
            <button type="button" className="square quiet" onClick={remove}>
              remove
            </button>
          </p>
        }
      />
      <LabelRow wide>
        <nav className="word-list detail-parts" aria-label={`${agent.name}'s parts`}>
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
      {part === "about" && <AgentAbout agent={agent} runs={itsRuns} live={live} />}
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
              <Link to={`/studio/comments?show=all&agent=${encodeURIComponent(agent.name)}`}>all its comments</Link>
            </p>
          )}
        </LabelRow>
      )}
      <AgentWindows
        agents={agents}
        boards={boards}
        addons={addons}
        onChanged={onChanged}
        pageAgent={agent}
        triggers={triggers}
        onTriggersChanged={loadTriggers}
      />
    </>
  );
}
