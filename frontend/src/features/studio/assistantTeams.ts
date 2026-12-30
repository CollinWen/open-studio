/**
 * assistantTeams: the assistants arranged as the teams they are: each
 * lead followed by those it leads, a step in, in the order they came. One with
 * no lead (or whose lead isn't in the list, as when a search leaves it out)
 * stands at the left edge.
 *
 * Also: the teams with a run going now put first (runningTeamsFirst), and a
 * list cut after so many rows without splitting a team (cutBetweenTeams).
 *
 * Used by AssistantRows (the assistants list, and the team on an assistant's page)
 * and AssistantManager.
 */

import type { Assistant } from "../../types/assistant";
import type { Run } from "../../types/run";
import { assistantNow } from "../entries/assistantNow";

export interface TeamPlace {
  assistant: Assistant;
  /** How many leads stand over it here. */
  depth: number;
  /** For each step in from the left, whether a line runs on down to a later teammate; the last is its own. */
  runsOn: boolean[];
  /** How many it leads here. */
  leading: number;
}

export function arrangeTeams(assistants: Assistant[]): TeamPlace[] {
  const names = new Set(assistants.map((one) => one.name));
  const placed = new Set<string>();
  const places: TeamPlace[] = [];

  const place = (assistant: Assistant, runsOn: boolean[]) => {
    if (placed.has(assistant.id)) return; // A loop in bad data.
    placed.add(assistant.id);
    const team = assistants.filter((one) => one.led_by === assistant.name && !placed.has(one.id));
    places.push({ assistant, depth: runsOn.length, runsOn, leading: team.length });
    team.forEach((one, index) => place(one, [...runsOn, index < team.length - 1]));
  };

  assistants.filter((one) => !names.has(one.led_by)).forEach((one) => place(one, []));
  assistants.forEach((one) => place(one, [])); // Any a loop left out.
  return places;
}

/** The whole team an assistant is on: its top lead and everyone under it. Just itself when it has none. */
export function teamOf(assistant: Assistant, assistants: Assistant[]): Assistant[] {
  const byName = new Map(assistants.map((one) => [one.name, one]));
  let top = assistant;
  const climbed = new Set([top.id]);
  for (let lead = byName.get(top.led_by); lead && !climbed.has(lead.id); lead = byName.get(top.led_by)) {
    climbed.add(lead.id);
    top = lead;
  }
  const team = [top];
  for (const member of team) team.push(...assistants.filter((one) => one.led_by === member.name && !team.includes(one)));
  return team;
}

/** The same assistants, every team with a run going now first, each in the order it came. */
export function runningTeamsFirst(assistants: Assistant[], runs: Run[]): Assistant[] {
  const busy = new Set<string>();
  for (const assistant of assistants)
    if (assistantNow(assistant, runs).going > 0) teamOf(assistant, assistants).forEach((one) => busy.add(one.id));
  return [...assistants.filter((one) => busy.has(one.id)), ...assistants.filter((one) => !busy.has(one.id))];
}

/** The first `count` places, and then the rest of the team the last one is on, so no team is cut in two. */
export function cutBetweenTeams(places: TeamPlace[], count: number): TeamPlace[] {
  let end = Math.min(count, places.length);
  while (end < places.length && places[end].depth > 0) end += 1;
  return places.slice(0, end);
}
