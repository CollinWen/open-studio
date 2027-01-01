/**
 * ModelField: a field to pick a model from OpenRouter's list (common ones
 * first) or type its id. onPick is called when you choose one, press enter
 * or click away; onType with every change in between.
 *
 * Used by ModelSettings (each job's model), AssistantModel (one assistant's)
 * and TokenForm (one run's).
 */

import type { ModelChoice } from "../../types/modelSetting";

interface Props {
  id: string;
  label: string;
  value: string;
  /** What's used when it's empty. */
  placeholder: string;
  choices: ModelChoice[];
  onType: (model: string) => void;
  onPick?: (model: string) => void;
}

export function ModelField({ id, label, value, placeholder, choices, onType, onPick }: Props) {
  return (
    <>
      <input
        id={id}
        list={`${id}-list`}
        value={value}
        placeholder={placeholder}
        aria-label={label}
        onChange={(event) => {
          onType(event.target.value);
          // A pick from the list arrives without a typing kind; save it then. Typed ids wait for
          // enter or a click away, so "openai/gpt-4o" isn't saved on the way to "openai/gpt-4o-mini".
          const typing = (event.nativeEvent as InputEvent).inputType;
          const picked = !typing || typing === "insertReplacementText";
          if (picked && choices.some((choice) => choice.id === event.target.value)) onPick?.(event.target.value);
        }}
        onBlur={() => onPick?.(value)}
        onKeyDown={(event) => event.key === "Enter" && onPick?.(value)}
      />
      <datalist id={`${id}-list`}>
        {choices.map((choice) => (
          <option key={choice.id} value={choice.id}>
            {choice.common ? `${choice.name} · common` : choice.name}
          </option>
        ))}
      </datalist>
    </>
  );
}
