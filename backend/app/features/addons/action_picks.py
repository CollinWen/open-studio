"""
Action picks: what an assistant may do with each add-on that runs through the
studio, one pick per action: "on" (the studio runs it at once), "ask" (it
waits for the owner to approve it) or off (not named: refused, and never
listed to its runs). New actions start off, so an assistant can only do
what the owner picked.

Picks are kept on the assistant (Assistant.addon_picks, by add-on and then
action) and read on every call, so a change applies to its live runs at once.
The sandbox's own add-ons (web, code, github) have no actions to pick: having
one is the pick.

Used by addons/relay.py (every call), assistants/service.py (keeping only
the picks of add-ons it has) and assistants/lead_rules.py (a lead gives no
more than it has).
"""

ON, ASK, OFF = "on", "ask", "off"
# How much each pick allows, to compare a lead's pick with what it gives.
_REACH = {OFF: 0, ASK: 1, ON: 2}


def pick_for(picks: dict, addon: str, tool: str) -> str:
    """The assistant's pick for this action of this add-on: on, ask or off."""
    pick = (picks.get(addon) or {}).get(tool, OFF)
    return pick if pick in (ON, ASK) else OFF


def kept_picks(addons: list[str], picks: dict) -> dict[str, dict[str, str]]:
    """Only the picks of add-ons it has, and only on and ask (off is the same as not named)."""
    kept = {}
    for addon, actions in picks.items():
        chosen = {tool: pick for tool, pick in (actions or {}).items() if pick in (ON, ASK)}
        if addon in addons and chosen:
            kept[addon] = chosen
    return kept


def picks_wider_than(picks: dict, limit: dict) -> list[str]:
    """The actions in `picks` that allow more than `limit` does ("gmail GMAIL_SEND_EMAIL"), for
    a lead giving picks: it gives no action more than its own pick for it."""
    wider = []
    for addon, actions in picks.items():
        for tool, pick in (actions or {}).items():
            if _REACH.get(pick, 0) > _REACH[pick_for(limit, addon, tool)]:
                wider.append(f"{addon} {tool}")
    return sorted(wider)
