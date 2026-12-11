/**
 * describeActionHint: an add-on action's hint of what it does, in words:
 * "only reads", "adds or changes things" or "can change or delete things"
 * (from Composio's own hints, or the studio's for its own actions); "" when
 * there's none.
 *
 * Used by AddonToolList (an add-on's actions) and AddonActionPicks (picking them).
 */

export function describeActionHint(tags: string[]): string {
  if (tags.includes("destructiveHint")) return "can change or delete things";
  if (tags.includes("readOnlyHint")) return "only reads";
  if (tags.includes("createHint") || tags.includes("updateHint")) return "adds or changes things";
  return "";
}
