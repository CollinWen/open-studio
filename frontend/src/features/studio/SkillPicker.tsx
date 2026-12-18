/**
 * SkillPicker: the line of an assistant's setup that shows the skills it
 * works with, as ovals, without laying out the whole catalog. The owner's own
 * picks are filled (a click takes one off); on an assistant that's already
 * there, the skills the studio chose for it from its setup follow, unfilled,
 * each saying why when pointed at (a click leaves it out: SkillChoiceNote
 * says what was chosen and left out, and gives them back). Any other skill is
 * found with the search under the line: while words are typed, the first few
 * that match (name or what it's for) show as ovals to add, and a count says
 * how many more match. A skill the owner picked but the assistant resources no
 * longer hold shows as "gone", picked, so one click takes it off. The skills
 * every run gets anyway aren't offered; a quiet note says so.
 *
 * Used by AssistantForm (adding one: no choice yet) and AssistantSetup (its page).
 */

import { useEffect, useState } from "react";
import { fetchSkills } from "../../api/skillsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { SearchField } from "../../components/SearchField";
import { WordChoice } from "../../components/WordChoice";
import type { Assistant } from "../../types/assistant";
import { CORE_SKILLS, type Skill } from "../../types/skill";
import { matchesSearch } from "./matchesSearch";
import { SkillChoiceNote } from "./SkillChoiceNote";

// How many matches of a search are shown to pick from at once.
const MATCHES_SHOWN = 12;

interface Props {
  picked: string[];
  onChange: (skills: string[]) => void;
  /** An assistant that's already there: its studio-chosen skills are shown, and can be left out. */
  assistant?: Assistant;
  onLeaveOut?: (skills: string[]) => void;
  onChooseAgain?: () => void;
  onCheckBack?: () => void;
}

export function SkillPicker({
  picked,
  onChange,
  assistant,
  onLeaveOut,
  onChooseAgain,
  onCheckBack,
}: Props) {
  const [catalog, setCatalog] = useState<Skill[] | null>(null);
  const [problem, setProblem] = useState("");
  const [words, setWords] = useState("");

  useEffect(() => {
    fetchSkills()
      .then(setCatalog)
      .catch((error) =>
        setProblem(error instanceof Error ? error.message : String(error)),
      );
  }, []);

  const leftOut = assistant?.skills_left_out ?? [];
  const chosen = (assistant?.chosen_skills ?? []).filter(
    (skill) => !picked.includes(skill.name) && !leftOut.includes(skill.name),
  );
  const has = new Set([...picked, ...chosen.map((skill) => skill.name)]);
  const offered = (catalog ?? []).filter(
    (skill) => !CORE_SKILLS.includes(skill.name),
  );
  const described = (name: string) =>
    offered.find((skill) => skill.name === name)?.description;
  const gone = catalog
    ? picked.filter((name) => !catalog.some((skill) => skill.name === name))
    : [];
  const matching = words
    ? offered.filter(
        (skill) =>
          !has.has(skill.name) &&
          matchesSearch(words, skill.name, skill.description),
      )
    : [];

  const add = (name: string) => {
    onChange([...picked, name]);
    if (leftOut.includes(name))
      onLeaveOut?.(leftOut.filter((one) => one !== name));
  };
  const takeOff = (name: string) =>
    onChange(picked.filter((one) => one !== name));

  return (
    <div className="fact">
      <span className="fact-caption">skills</span>
      <p className="word-list is-ovals" role="group" aria-label="skills">
        {!catalog && !problem && <LoadingWord>reading</LoadingWord>}
        {problem && <span className="quiet">{problem}</span>}
        {picked
          .filter((name) => !gone.includes(name))
          .map((name) => (
            <WordChoice
              key={name}
              label={name}
              look="oval"
              hint={described(name)}
              active
              onPick={() => takeOff(name)}
            />
          ))}
        {chosen.map((skill) => (
          <WordChoice
            key={skill.name}
            label={skill.name}
            look="oval"
            className=""
            hint={`Chosen by the studio: ${skill.reason || described(skill.name) || ""} A click leaves it out.`}
            active={false}
            onPick={() => onLeaveOut?.([...leftOut, skill.name])}
          />
        ))}
        {matching.slice(0, MATCHES_SHOWN).map((skill) => (
          <WordChoice
            key={skill.name}
            label={skill.name}
            look="oval"
            hint={skill.description}
            active={false}
            onPick={() => add(skill.name)}
          />
        ))}
        {gone.map((name) => (
          <WordChoice
            key={name}
            label={`${name} (gone)`}
            look="oval"
            active
            onPick={() => takeOff(name)}
          />
        ))}
      </p>
      {catalog && (
        <SearchField
          value={words}
          onSearch={setWords}
          placeholder={`add one: find among ${offered.length}`}
        />
      )}
      {words && (
        <p className="fact-note">
          {matching.length === 0
            ? "None match."
            : matching.length > MATCHES_SHOWN
              ? `${matching.length - MATCHES_SHOWN} more match: add words.`
              : `${matching.length} match.`}
        </p>
      )}
      {assistant ? (
        <SkillChoiceNote
          assistant={assistant}
          onGiveBack={onLeaveOut}
          onChooseAgain={onChooseAgain}
          onCheckBack={onCheckBack}
        />
      ) : (
        <p className="fact-note">
          Once it's added, the studio chooses its skills from its setup; add any
          it must have.
        </p>
      )}
      <p className="fact-note">Every run also gets {CORE_SKILLS.join(", ")}.</p>
    </div>
  );
}
