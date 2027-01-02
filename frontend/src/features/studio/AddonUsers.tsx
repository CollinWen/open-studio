/**
 * AddonUsers: the assistants that use one add-on, in the add-ons list. A few
 * are named, each a link to its page; past that, "and 147 more" shows the rest
 * in place, so a row given to hundreds of assistants stays a few lines tall
 * until you ask for them all. In a card (`names` off) it's only the count.
 *
 * Used by AddonManager.
 */

import { useState } from "react";
import { Link } from "react-router-dom";
import type { Assistant } from "../../types/assistant";

// How many are named before the rest wait behind "and N more".
const NAMED = 5;

export function AddonUsers({ users, names = true }: { users: Assistant[]; names?: boolean }) {
  const [all, setAll] = useState(false);
  if (users.length === 0) return <span className="quiet">no assistant yet</span>;
  if (!names) return <>{users.length === 1 ? users[0].name : `${users.length} assistants`}</>;

  // Naming all but one would save nothing; "and 1 more" is never shown.
  const named = all || users.length <= NAMED + 1 ? users : users.slice(0, NAMED);
  return (
    <span className="word-list">
      {named.map((assistant) => (
        <Link key={assistant.id} to={`/studio/assistants/${assistant.id}`}>
          {assistant.name}
        </Link>
      ))}
      {named.length < users.length && (
        <button type="button" className="quiet" onClick={() => setAll(true)}>
          and {users.length - named.length} more
        </button>
      )}
    </span>
  );
}
