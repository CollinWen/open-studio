/**
 * Texting data shapes, matching backend/app/features/texting/schemas.py: the
 * owner's phone linked to the studio's Linq line, as the settings page shows it.
 */

export interface PhoneLink {
  /** False when the studio has no Linq line set up (key, number and webhook secret): nothing can be linked. */
  texting_on: boolean;
  /** The studio's own line: the number to text once linked. */
  studio_number: string;
  /** none: no phone. waiting: a code was texted to `phone`. linked: texts from `phone` reach the studio. */
  state: "none" | "waiting" | "linked";
  phone: string;
  linked_at: string | null;
}
