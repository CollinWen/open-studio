/**
 * AgentDetail ( /studio/agents/<id> ): one agent, laid out like an entry's
 * page under its name (StudioPage sets the name as the intro). The control
 * band holds what the owner does with it: change it, read its AGENTS.md,
 * issue it a token (each opens a window, AgentWindows), pause or resume it,
 * remove it. Then a narrow column of facts (its id, what it's doing now,
 * when it was last seen, its boards, add-ons and skills) beside a wide one
 * to read: what it's for and its manifest. Under them, its latest runs
 * (RunList, each opening its own page) and its latest comments
 * (CommentList), each with a link to all of them.
 *
 * Used by StudioPage, which loads the agents, boards, add-ons and runs;
 * this loads the agent's comments.
 */

import { useEffect, useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import { removeAgent, updateAgent } from "../../api/agentsApi";
import { fetchComments } from "../../api/commentsApi";
import { ControlBand } from "../../components/ControlBand";
import { LabelRow } from "../../components/LabelRow";
import { MarkdownText } from "../../components/MarkdownText";
import { WordChoice } from "../../components/WordChoice";
import type { Addon } from "../../types/addon";
import type { Agent } from "../../types/agent";
import type { Comment } from "../../types/comment";
import type { Board } from "../../types/entry";
import type { Run } from "../../types/run";
import { formatTimeAgo } from "../entries/formatTimeAgo";
import { boardPath } from "../grid/boardPath";
import { AgentWindows } from "./AgentWindows";
import { CommentList } from "./CommentList";
import { RunList } from "./RunList";
import { useAgentWindowParam } from "./useAgentWindowParam";

const LATEST = 5;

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
  const [comments, setComments] = useState<Comment[] | null>(null);
  const [message, setMessage] = useState("");
  const itsRuns = runs.filter((run) => run.agent_id === agent.id);

  useEffect(() => {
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

  const facts: [string, ReactNode][] = [
    ["Id", agent.id],
    ["Doing now", agent.active ? agent.status || <span className="quiet">no status yet</span> : "paused"],
    ["Last seen", agent.last_seen_at ? formatTimeAgo(agent.last_seen_at) : "never"],
    [
      "Boards",
      agent.boards.length ? (
        <span className="word-list">
          {agent.boards.map((slug) => (
            <Link key={slug} to={boardPath(slug)} className="is-underlined">
              {slug}
            </Link>
          ))}
        </span>
      ) : (
        "none yet"
      ),
    ],
    ["Add-ons", agent.addons.join(", ") || "none"],
    ["Skills", agent.skills.join(", ") || "only the studio's own"],
  ];

  return (
    <>
      <ControlBand
        label="Agent"
        controls={
          <div className="browse-controls word-list">
            <button type="button" className="square is-primary" onClick={() => windows.openTokenIssue(agent.name)} disabled={!agent.active}>
              issue token
            </button>
            <button type="button" className="square quiet" onClick={() => windows.openAgentEdit(agent.name)}>
              change
            </button>
            <button type="button" className="square quiet" onClick={() => windows.openAgentsMd(agent.name)}>
              AGENTS.md
            </button>
            <WordChoice
              label={agent.active ? "pause" : "resume"}
              active={!agent.active}
              onPick={() => act(() => updateAgent(agent.name, { active: !agent.active }))}
            />
            <button type="button" className="square quiet" onClick={remove}>
              remove
            </button>
            {message && <span>{message}</span>}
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
            {agent.description && <p className="detail-lead">{agent.description}</p>}
            {agent.manifest ? (
              <MarkdownText text={agent.manifest} />
            ) : (
              <p className="quiet">No manifest yet: change it to say what this agent is for.</p>
            )}
          </div>
        </div>
      </LabelRow>
      <LabelRow rule="single" label={`Runs (${itsRuns.length})`}>
        <RunList runs={itsRuns.slice(0, LATEST)} compact />
        {itsRuns.length > LATEST && (
          <p className="detail-more">
            <Link to={`/studio/runs?agent=${encodeURIComponent(agent.name)}`}>all {itsRuns.length} runs</Link>
          </p>
        )}
      </LabelRow>
      <LabelRow rule="single" label="Comments">
        {comments && <CommentList comments={comments.slice(0, LATEST)} empty="It hasn't commented on anything yet." />}
        {comments && comments.length > LATEST && (
          <p className="detail-more">
            <Link to={`/studio/comments?show=all&agent=${encodeURIComponent(agent.name)}`}>all its comments</Link>
          </p>
        )}
      </LabelRow>
      <AgentWindows agents={agents} boards={boards} addons={addons} onChanged={onChanged} />
    </>
  );
}
