/**
 * AccentChoice: the pick of the site's one accent color (the square under
 * a picked word, a picked tag's oval, the small marks that say what's new
 * or a write-up): red, the default, or orange, blue, green or plain ink.
 * Each word has a small swatch of its color before it.
 *
 * Kept in this browser (localStorage), like the paper (ThemeChoice); sets
 * data-accent on <html>, and styles/tokens.css holds each color for light
 * and dark paper. index.html applies the saved pick before the first paint
 * and reads the same key, so change both together.
 * Used by the studio's settings (features/studio/StudioSettings.tsx).
 */

import { useState } from "react";

export const ACCENTS = ["red", "orange", "blue", "green", "ink"] as const;
type Accent = (typeof ACCENTS)[number];

const STORAGE_KEY = "open-studio-accent";

export function AccentChoice() {
  const [accent, setAccent] = useState<Accent>(readSavedAccent);

  const pick = (next: Accent) => {
    setAccent(next);
    if (next === "red") delete document.documentElement.dataset.accent;
    else document.documentElement.dataset.accent = next;
    try {
      if (next === "red") localStorage.removeItem(STORAGE_KEY);
      else localStorage.setItem(STORAGE_KEY, next);
    } catch {
      // Storage can be blocked (private windows); the pick still holds for this visit.
    }
  };

  return (
    <span className="word-list" role="group" aria-label="Accent">
      {ACCENTS.map((name) => (
        <button
          key={name}
          type="button"
          className={accent === name ? "square is-picked" : "square quiet"}
          aria-pressed={accent === name}
          onClick={() => pick(name)}
        >
          <span className="accent-swatch" style={{ background: `var(--accent-${name})` }} aria-hidden="true" />
          {name}
        </button>
      ))}
    </span>
  );
}

function readSavedAccent(): Accent {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    return ACCENTS.find((name) => name === saved) ?? "red";
  } catch {
    return "red";
  }
}
