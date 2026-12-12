/**
 * SkillPicker: the line of an assistant's setup where the owner picks an
 * assistant's skills, as ovals, from the skills the studio can give (read from
 * the assistant resources). Pointing at one shows what it's for. A skill the
 * assistant still has but the assistant resources no longer hold shows as "gone",
 * picked, so one click takes it off. Set as a fact: a small caption over the ovals. The two every run gets anyway
 * (open-studio, studio-collaborator) aren't offered; a quiet note says so.
 *
 * A long catalog (more than SHOW_ALL_UP_TO) isn't laid out in full: the
 * line holds only the picked skills, then a search ("find among 230"); while
 * words are typed, the first few skills they match (name or what it's for)
 * show as ovals to pick, and a count says how many more match.
 *
 * Used by AssistantForm (adding one) and AssistantSetup (its page).
 */

import { useEffect, useState } from "react";
import { fetchSkills } from "../../api/skillsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { SearchField } from "../../components/SearchField";
import { WordChoice } from "../../components/WordChoice";
import { matchesSearch } from "./matchesSearch";
import { CORE_SKILLS, type Skill } from "../../types/skill";

// Up to this many skills on offer, every one is shown; past it, only the picked ones and a search.
const SHOW_ALL_UP_TO = 24;
// How many matches of a search are shown to pick from at once.
const MATCHES_SHOWN = 12;

interface Props {
  picked: string[];
  onChange: (skills: string[]) => void;
}

export function SkillPicker({ picked, onChange }: Props) {
  const [catalog, setCatalog] = useState<Skill[] | null>(null);
  const [problem, setProblem] = useState("");
  const [words, setWords] = useState("");

  useEffect(() => {
    fetchSkills()
      .then(setCatalog)
      .catch((error) => setProblem(error instanceof Error ? error.message : String(error)));
  }, []);

  const offered = (catalog ?? []).filter((skill) => !CORE_SKILLS.includes(skill.name));
  const gone = catalog ? picked.filter((name) => !catalog.some((skill) => skill.name === name)) : [];
  const toggle = (name: string) =>
    onChange(picked.includes(name) ? picked.filter((one) => one !== name) : [...picked, name]);
  const long = offered.length > SHOW_ALL_UP_TO;
  const matching = words
    ? offered.filter((skill) => !picked.includes(skill.name) && matchesSearch(words, skill.name, skill.description))
    : [];
  const shown = long ? [...offered.filter((skill) => picked.includes(skill.name)), ...matching.slice(0, MATCHES_SHOWN)] : offered;

  return (
    <div className="fact">
      <span className="fact-caption">skills</span>
      <p className="word-list is-ovals" role="group" aria-label="skills">
        {!catalog && !problem && <LoadingWord>reading</LoadingWord>}
        {problem && <span className="quiet">{problem}</span>}
        {shown.map((skill) => (
          <WordChoice
            key={skill.name}
            label={skill.name}
            look="oval"
            hint={skill.description}
            active={picked.includes(skill.name)}
            onPick={() => toggle(skill.name)}
          />
        ))}
        {gone.map((name) => (
          <WordChoice key={name} label={`${name} (gone)`} look="oval" active onPick={() => toggle(name)} />
        ))}
      </p>
      {long && (
        <p className="word-list">
          <SearchField value={words} onSearch={setWords} placeholder={`find among ${offered.length}`} />
          {words && (
            <span className="quiet">
              {matching.length === 0
                ? "none match"
                : matching.length > MATCHES_SHOWN
                  ? `${matching.length - MATCHES_SHOWN} more match: add words`
                  : `${matching.length} match`}
            </span>
          )}
        </p>
      )}
      <p className="fact-note">Every run also gets {CORE_SKILLS.join(" and ")}.</p>
    </div>
  );
}
