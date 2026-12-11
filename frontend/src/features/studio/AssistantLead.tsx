/**
 * AssistantLead: the lead lines of an assistant's setup, where the owner
 * sets who manages what, each pick saved at once:
 *
 *   an assistant led by a lead   who leads it (a link), and "give back",
 *                                which puts it under no one
 *   any other                    "lead: off · on"; on, the boards it leads
 *                                (ovals, from its own) and what it may do
 *                                there (ovals, all at first), then the
 *                                assistants it leads; off, which lead (if
 *                                any) should lead it
 *
 * Each line is a fact: a small caption over its value.
 *
 * Used by AssistantSetup. The rules (one lead each, a lead is never led) are
 * the backend's (assistants/lead_rules.py); a refusal shows beside the picks.
 */

import { useState } from "react";
import { Link } from "react-router-dom";
import { updateAssistant, type LeadSettings } from "../../api/assistantsApi";
import { WordChoice } from "../../components/WordChoice";
import { LEAD_CAPABILITIES, type Assistant, type LeadCapability } from "../../types/assistant";
import { HOME_BOARD } from "../grid/boardPath";

interface Props {
  assistant: Assistant;
  assistants: Assistant[];
  onChanged: () => void;
}

const CAPABILITIES = Object.keys(LEAD_CAPABILITIES) as LeadCapability[];

export function AssistantLead({ assistant, assistants, onChanged }: Props) {
  const [problem, setProblem] = useState("");
  const save = (changes: Partial<LeadSettings>) =>
    updateAssistant(assistant.name, changes)
      .then(() => setProblem(""))
      .then(onChanged)
      .catch((error) => setProblem(error instanceof Error ? error.message : String(error)));
  const toggled = (list: string[], one: string) => (list.includes(one) ? list.filter((item) => item !== one) : [...list, one]);
  const pathOf = (one: Assistant) => `/studio/assistants/${one.id}`;
  const lead = assistants.find((one) => one.name === assistant.led_by);
  const leading = assistants.filter((one) => one.led_by === assistant.name);
  const leads = assistants.filter((one) => one.lead && one.name !== assistant.name);

  if (assistant.led_by) {
    return (
      <div className="fact">
        <span className="fact-caption">led by</span>
        <p className="word-list">
          <span>
            {lead ? <Link to={pathOf(lead)}>{lead.name}</Link> : assistant.led_by}
            {assistant.created_by !== "owner" && <span className="quiet">, which made it</span>}
          </span>
          <button type="button" className="square quiet" onClick={() => save({ led_by: "" })}>
            give back to you
          </button>
          {problem && <span className="quiet">{problem}</span>}
        </p>
      </div>
    );
  }

  return (
    <>
      <div className="fact">
        <span className="fact-caption">lead</span>
        <p className="word-list" role="group" aria-label="lead">
          <WordChoice label="off" active={!assistant.lead} onPick={() => save({ lead: false })} />
          <WordChoice label="on" active={assistant.lead} onPick={() => save({ lead: true })} />
        </p>
      </div>
      {assistant.lead ? (
        <>
          <div className="fact">
            <span className="fact-caption">boards it leads</span>
            <p className="word-list is-ovals" role="group" aria-label="boards it leads">
              {assistant.boards
                .filter((slug) => slug !== HOME_BOARD)
                .map((slug) => (
                  <WordChoice
                    key={slug}
                    label={slug}
                    look="oval"
                    active={assistant.lead_boards.includes(slug)}
                    onPick={() => save({ lead_boards: toggled(assistant.lead_boards, slug) })}
                  />
                ))}
            </p>
          </div>
          <div className="fact">
            <span className="fact-caption">what it may do there</span>
            <p className="word-list is-ovals" role="group" aria-label="what it may do">
              {CAPABILITIES.map((one) => (
                <WordChoice
                  key={one}
                  label={one}
                  look="oval"
                  hint={LEAD_CAPABILITIES[one]}
                  active={assistant.lead_can.includes(one)}
                  onPick={() => save({ lead_can: toggled(assistant.lead_can, one) })}
                />
              ))}
            </p>
          </div>
          <div className="fact">
            <span className="fact-caption">its assistants</span>
            {leading.length ? (
              <p className="word-list">
                {leading.map((one) => (
                  <Link key={one.id} to={pathOf(one)}>
                    {one.name}
                  </Link>
                ))}
              </p>
            ) : (
              <p className="fact-note">None yet: it makes them, or you hand them over on their pages.</p>
            )}
          </div>
        </>
      ) : (
        leads.length > 0 && (
          <div className="fact">
            <span className="fact-caption">led by</span>
            <p className="word-list is-ovals" role="group" aria-label="led by">
              {leads.map((one) => (
                <WordChoice key={one.id} label={one.name} look="oval" active={false} onPick={() => save({ led_by: one.name })} />
              ))}
            </p>
          </div>
        )
      )}
      {problem && <p className="fact-note">{problem}</p>}
    </>
  );
}
