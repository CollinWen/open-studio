/**
 * Assistant lineage: the ids of an assistant's leads, from the top one down
 * to its own, which is what its glyph inherits from. Leads are named in
 * `led_by`, so this walks the names through the list of assistants; an
 * assistant with no lead has an empty lineage.
 *
 * Used by AssistantGlyph.tsx.
 */

import type { Assistant } from "../../types/assistant";

/** Deeper than any lead tree the studio allows; stops a loop in bad data. */
const DEEPEST_LINE = 8;

export function assistantLineage(assistant: Assistant, assistants: Assistant[]): string[] {
  const lineage: string[] = [];
  let leadName = assistant.led_by;
  while (leadName && lineage.length < DEEPEST_LINE) {
    const lead = assistants.find((one) => one.name === leadName);
    if (!lead || lead.id === assistant.id || lineage.includes(lead.id)) break;
    lineage.unshift(lead.id);
    leadName = lead.led_by;
  }
  return lineage;
}
