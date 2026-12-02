/**
 * tokenLengths: how long a token can be picked to last, from a quick single
 * task to a harness that keeps working, and the one picked unless you choose.
 * The longest the backend allows is RUN_MINUTES_MAX (90 days, config.py).
 *
 * A run the studio starts on its launcher is always short (LAUNCHED_RUN_MINUTES_MAX,
 * two hours, in config.py), so it gets its own, shorter lengths.
 *
 * Used by TokenForm.
 */

const HOUR = 60;
const DAY = 24 * HOUR;

export const TOKEN_LENGTHS = [
  { label: "20 min", minutes: 20 },
  { label: "4 h", minutes: 4 * HOUR },
  { label: "1 day", minutes: DAY },
  { label: "30 days", minutes: 30 * DAY },
  { label: "90 days", minutes: 90 * DAY },
];

export const DEFAULT_TOKEN_LENGTH = TOKEN_LENGTHS[1];

export const LAUNCHED_LENGTHS = [
  { label: "20 min", minutes: 20 },
  { label: "1 h", minutes: HOUR },
  { label: "2 h", minutes: 2 * HOUR },
];

export const DEFAULT_LAUNCHED_LENGTH = LAUNCHED_LENGTHS[1];
