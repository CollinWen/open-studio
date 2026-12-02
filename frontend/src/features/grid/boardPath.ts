/**
 * boardPath: the address of a board's page. The home board is the site's
 * front page ("/"); every other board lives at "/b/<slug>".
 *
 * Used wherever a board is linked: the browse panel, the entry page, the studio and the entry form.
 */

export const HOME_BOARD = "home";

export function boardPath(slug: string): string {
  return slug === HOME_BOARD ? "/" : `/b/${slug}`;
}
