/**
 * useSteadyOrder: holds a list's order still while it's on screen. The
 * assistants list puts teams with a run going first, and the runs refresh
 * every few seconds; without this, a run starting or ending would move a
 * whole team up or down under the pointer. The order is taken once the runs
 * are in (`ready`) and taken again only when `key` changes (a new search) or
 * the page is opened again. Something new (an assistant just added) comes
 * first; one that's gone simply drops out.
 *
 * Used by AssistantManager.
 */

import { useRef } from "react";

export function useSteadyOrder<T extends { id: string }>(fresh: T[], key: string, ready: boolean): T[] {
  const held = useRef<{ key: string; ready: boolean; places: Map<string, number> } | null>(null);
  const current = held.current;
  if (!current || current.key !== key || (ready && !current.ready)) {
    held.current = { key, ready, places: new Map(fresh.map((item, index) => [item.id, index])) };
    return fresh;
  }
  const place = (item: T) => current.places.get(item.id) ?? -1;
  return fresh
    .map((item, index) => ({ item, index }))
    .sort((a, b) => place(a.item) - place(b.item) || a.index - b.index)
    .map(({ item }) => item);
}
