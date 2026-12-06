/**
 * AssistantLead: the "lead" frame of an assistant's page, where the owner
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
 * Used by AssistantDetail. The rules (one lead each, a lead is never led) are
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
      <p className="word-list">
        <span>
          Led by {lead ? <Link to={pathOf(lead)} className="is-underlined">{lead.name}</Link> : assistant.led_by}
          {assistant.created_by !== "owner" && <span className="quiet">, which made it</span>}
        </span>
        <button type="button" className="square quiet" onClick={() => save({ led_by: "" })}>
          give back to you
        </button>
        {problem && <span className="quiet">{problem}</span>}
      </p>
    );
  }

  return (
    <div className="studio-form">
      <p className="word-list" role="group" aria-label="lead">
        <span className="quiet">lead</span>
        <WordChoice label="off" active={!assistant.lead} onPick={() => save({ lead: false })} />
        <WordChoice label="on" active={assistant.lead} onPick={() => save({ lead: true })} />
      </p>
      {assistant.lead ? (
        <>
          <p className="word-list is-ovals" role="group" aria-label="boards it leads">
            <span className="quiet">leads</span>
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
          <p className="word-list is-ovals" role="group" aria-label="what it may do">
            <span className="quiet">may</span>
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
          <p className="word-list">
            <span className="quiet">its assistants</span>
            {leading.length ? (
              leading.map((one) => (
                <Link key={one.id} to={pathOf(one)} className="is-underlined">
                  {one.name}
                </Link>
              ))
            ) : (
              <span className="quiet">none yet: it makes them, or you hand them over on their pages</span>
            )}
          </p>
        </>
      ) : (
        leads.length > 0 && (
          <p className="word-list is-ovals" role="group" aria-label="led by">
            <span className="quiet">led by</span>
            {leads.map((one) => (
              <WordChoice key={one.id} label={one.name} look="oval" active={false} onPick={() => save({ led_by: one.name })} />
            ))}
          </p>
        )
      )}
      {problem && <p className="quiet">{problem}</p>}
    </div>
  );
}
