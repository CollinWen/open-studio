/**
 * SkillPicker: the line of an assistant's setup where the owner picks an
 * assistant's skills, as ovals, from the skills the studio can give (read from
 * the assistant resources). Pointing at one shows what it's for. A skill the
 * assistant still has but the assistant resources no longer hold shows as "gone",
 * picked, so one click takes it off. Set as a fact: a small caption over the ovals. The two every run gets anyway
 * (open-studio, studio-collaborator) aren't offered; a quiet note says so.
 *
 * Used by AssistantForm (adding one) and AssistantSetup (its page).
 */

import { useEffect, useState } from "react";
import { fetchSkills } from "../../api/skillsApi";
import { LoadingWord } from "../../components/LoadingWord";
import { WordChoice } from "../../components/WordChoice";
import { CORE_SKILLS, type Skill } from "../../types/skill";

interface Props {
  picked: string[];
  onChange: (skills: string[]) => void;
}

export function SkillPicker({ picked, onChange }: Props) {
  const [catalog, setCatalog] = useState<Skill[] | null>(null);
  const [problem, setProblem] = useState("");

  useEffect(() => {
    fetchSkills()
      .then(setCatalog)
      .catch((error) => setProblem(error instanceof Error ? error.message : String(error)));
  }, []);

  const offered = (catalog ?? []).filter((skill) => !CORE_SKILLS.includes(skill.name));
  const gone = catalog ? picked.filter((name) => !catalog.some((skill) => skill.name === name)) : [];
  const toggle = (name: string) =>
    onChange(picked.includes(name) ? picked.filter((one) => one !== name) : [...picked, name]);

  return (
    <div className="fact">
      <span className="fact-caption">skills</span>
      <p className="word-list is-ovals" role="group" aria-label="skills">
        {!catalog && !problem && <LoadingWord>reading</LoadingWord>}
        {problem && <span className="quiet">{problem}</span>}
        {offered.map((skill) => (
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
      <p className="fact-note">Every run also gets {CORE_SKILLS.join(" and ")}.</p>
    </div>
  );
}
