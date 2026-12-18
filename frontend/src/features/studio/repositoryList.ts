/**
 * repositoryList: reads the repositories a github add-on reaches from what
 * the owner typed ("CollinWen/lamps, CollinWen/nets", or one per line):
 * each "owner/name" once, and any word that isn't one, to point out.
 *
 * Used by AddonForm and AddonGuideEditor.
 */

import { REPOSITORY_NAME } from "../../types/addon";

export function readRepositories(text: string): { repositories: string[]; notRepositories: string[] } {
  const words = text.split(/[\s,]+/).filter(Boolean);
  return {
    repositories: [...new Set(words.filter((word) => REPOSITORY_NAME.test(word)))],
    notRepositories: words.filter((word) => !REPOSITORY_NAME.test(word)),
  };
}

/** The hint under the field: what the repositories mean, or which words aren't one. */
export function describeRepositories(notRepositories: string[]): string {
  return notRepositories.length
    ? `not owner/name: ${notRepositories.join(", ")}`
    : "Its runs get a one-hour GitHub token from the studio's GitHub App that reaches only these. Empty: the sandbox's own credentials.";
}
