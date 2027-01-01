/**
 * AssistantModel: the model an assistant's runs use, on its page's setup.
 * Empty, it's the studio's model for runs (the settings page). Saved when you
 * pick one, press enter or click away.
 *
 * Used by AssistantSetup. A model for one run only is picked in TokenForm.
 */

import { useState } from "react";
import { ModelField } from "./ModelField";
import { describeDefaultModel, useRunsModel } from "./useRunsModel";

interface Props {
  model: string;
  onSave: (model: string) => void;
}

export function AssistantModel({ model, onSave }: Props) {
  const [typed, setTyped] = useState(model);
  const job = useRunsModel();
  return (
    <label className="fact">
      <span className="fact-caption">model</span>
      <ModelField
        id="assistant-model"
        label="the model its runs use"
        value={typed}
        placeholder={describeDefaultModel(job)}
        choices={job?.choices ?? []}
        onType={setTyped}
        onPick={(next) => next.trim() !== model && onSave(next.trim())}
      />
    </label>
  );
}
