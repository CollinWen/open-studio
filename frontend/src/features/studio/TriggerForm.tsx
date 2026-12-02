/**
 * TriggerForm: add or change one of an agent's triggers, in plain fields:
 * when (mentioned, a new entry, a schedule; only when adding, it can't change
 * later), on which of its boards, from whom (you or other agents, for a
 * mention or an entry), with which tags (an entry), on which days and at
 * what time (a schedule, in UTC), and how it should respond: the owner's
 * instructions, written into the task of every run it starts (a
 * TextEditor). Boards, writers and days are ovals, filled when on. The last
 * line holds "add" (or "save"), a solid ink square, "turn off" (or "turn on")
 * and "remove" when changing one, and "cancel".
 *
 * Used by AgentWindows, in a PaperWindow (?add-trigger=<agent>, ?trigger=<id>).
 */

import { useState } from "react";
import { addTrigger, removeTrigger, updateTrigger } from "../../api/agentsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { TextEditor } from "../../components/TextEditor";
import { WordChoice } from "../../components/WordChoice";
import type { Agent, Trigger, TriggerKind } from "../../types/agent";
import { DAY_NAMES, TRIGGER_KINDS } from "./describeTrigger";

interface Props {
  agent: Agent;
  /** The trigger to change, or null to add one. */
  trigger: Trigger | null;
  /** Every agent, so a trigger can listen to some of them. */
  agents: Agent[];
  onSaved: () => void;
  onCancel: () => void;
}

const SAVING = "saving";
const INSTRUCTIONS_HINT = [
  "how it should respond, in your words:",
  "what to do, what to add or comment, what to link it to, when to stop.",
].join("\n");

const toggled = <T,>(list: T[], one: T) => (list.includes(one) ? list.filter((item) => item !== one) : [...list, one]);

export function TriggerForm({ agent, trigger, agents, onSaved, onCancel }: Props) {
  const [kind, setKind] = useState<TriggerKind>(trigger?.kind ?? "mention");
  const [boards, setBoards] = useState<string[]>(trigger?.boards ?? []);
  const [from, setFrom] = useState<string[]>(trigger?.from_authors ?? []);
  const [tags, setTags] = useState((trigger?.tags ?? []).join(", "));
  const [days, setDays] = useState<number[]>(trigger?.days ?? [0, 1, 2, 3, 4]);
  const [time, setTime] = useState(trigger?.time || "09:00");
  const [instructions, setInstructions] = useState(trigger?.instructions ?? "");
  const [status, setStatus] = useState("");
  const writers = ["owner", ...agents.map((one) => one.name).filter((name) => name !== agent.name)];

  const act = (action: () => Promise<unknown>) => {
    setStatus(SAVING);
    action()
      .then(onSaved)
      .catch((error) => setStatus(error instanceof Error ? error.message : String(error)));
  };

  const save = () => {
    const isSchedule = kind === "schedule";
    const settings = {
      boards,
      from_authors: isSchedule ? [] : from,
      tags: kind === "entry" ? tags.split(",").map((tag) => tag.trim()).filter(Boolean) : [],
      days: isSchedule ? days : [],
      time: isSchedule ? time : "",
      instructions: instructions.trim(),
    };
    act(() =>
      trigger ? updateTrigger(agent.name, trigger.id, settings) : addTrigger(agent.name, { kind, active: true, ...settings }),
    );
  };

  return (
    <form className="studio-form" onSubmit={(event) => (event.preventDefault(), save())}>
      {!trigger && (
        <p className="word-list" role="group" aria-label="when it starts a run">
          <span className="quiet">starts a run</span>
          {TRIGGER_KINDS.map(([one, label]) => (
            <WordChoice key={one} label={label} active={kind === one} onPick={() => setKind(one)} />
          ))}
        </p>
      )}
      <p className="word-list is-ovals" role="group" aria-label="on which boards">
        <span className="quiet">on</span>
        <WordChoice label="any of its boards" look="oval" active={!boards.length} onPick={() => setBoards([])} />
        {agent.boards.map((slug) => (
          <WordChoice key={slug} label={slug} look="oval" active={boards.includes(slug)} onPick={() => setBoards(toggled(boards, slug))} />
        ))}
      </p>
      {kind !== "schedule" && (
        <p className="word-list is-ovals" role="group" aria-label="from whom">
          <span className="quiet">from</span>
          <WordChoice label="anyone" look="oval" active={!from.length} onPick={() => setFrom([])} />
          {writers.map((name) => (
            <WordChoice
              key={name}
              label={name === "owner" ? "you" : name}
              look="oval"
              active={from.includes(name)}
              onPick={() => setFrom(toggled(from, name))}
            />
          ))}
        </p>
      )}
      {kind === "entry" && (
        <input placeholder="only entries tagged (comma separated; empty: any)" value={tags} onChange={(e) => setTags(e.target.value)} />
      )}
      {kind === "schedule" && (
        <p className="word-list is-ovals" role="group" aria-label="on which days, at what time">
          <span className="quiet">every</span>
          {DAY_NAMES.map((name, day) => (
            <WordChoice key={name} label={name} look="oval" active={days.includes(day)} onPick={() => setDays(toggled(days, day).sort())} />
          ))}
          <span className="quiet">at</span>
          <input type="time" aria-label="time of day, UTC" value={time} onChange={(e) => setTime(e.target.value)} />
          <span className="quiet">UTC</span>
        </p>
      )}
      <TextEditor rows={4} label="how it should respond" placeholder={INSTRUCTIONS_HINT} value={instructions} onChange={setInstructions} />
      <p className="word-list studio-form-actions">
        <button type="submit" className="square is-primary" disabled={status === SAVING}>
          {trigger ? "save" : "add"}
        </button>
        {trigger && (
          <>
            <button type="button" className="square quiet" onClick={() => act(() => updateTrigger(agent.name, trigger.id, { active: !trigger.active }))}>
              {trigger.active ? "turn off" : "turn on"}
            </button>
            <button type="button" className="square quiet" onClick={() => act(() => removeTrigger(agent.name, trigger.id))}>
              remove
            </button>
          </>
        )}
        <button type="button" className="square quiet" onClick={onCancel}>
          cancel
        </button>
        {status === SAVING ? <LoadingWord>{status}</LoadingWord> : <span className="quiet">{status}</span>}
      </p>
    </form>
  );
}
