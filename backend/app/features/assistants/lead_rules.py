"""
Lead rules: what a lead may do, and to which assistants. A lead is an ordinary
assistant the owner has given a lead grant (its `lead` switch, the boards it
leads and what it may do there, `lead_can`); it acts only on the assistants
led by it (`led_by`).

The rules, checked on every call (so turning a lead off, or unticking one of
its capabilities, stops it at once):
  - its run must carry the "lead" scope and its assistant must be a lead now
  - it does only what its grant ticks (LEAD_CAPABILITIES)
  - only to assistants in its branch of the tree: led by it, or (when leads
    under leads come) by an assistant led by it; never itself
  - an assistant has one lead at most, and a lead is never led (one level for
    now, LEAD_LEVELS_MAX), so two leads can't touch each other
  - it touches boards only among those it leads, and gives only add-ons it has,
    each action no further than its own pick for it (on, ask, off)
  - a run it starts for one gets only the add-ons both have, so it can't use,
    through an assistant the owner handed it, an add-on it hasn't been given

Used by lead_service.py (a lead acting) and service.py (the owner setting a
grant or handing an assistant over). The changes themselves are in lead_service.py.
"""

from collections.abc import Iterable
from typing import NamedTuple

from sqlmodel import Session, select

from app.features.addons import action_picks
from app.features.assistants.models import Assistant

# What a lead may be allowed to do; the owner ticks them (all, when the grant is first turned on).
LEAD_CAPABILITIES: dict[str, str] = {
    "create": "add assistants (they arrive paused) on the boards it leads",
    "change": "change what they're for: description, manifest, skills",
    "give": "change their boards (among those it leads) and add-ons (among its own)",
    "triggers": "add, change and remove their triggers",
    "runs": "start a run for one, on the launcher",
    "pause": "pause and resume them",
    "remove": "remove ones it created",
}
# How deep the tree of leads may go: 1, a lead's assistants can't lead others (yet).
LEAD_LEVELS_MAX = 1
LEAD_SCOPE = "lead"


class LeadSummary(NamedTuple):
    """What a lead's AGENTS.md says it leads: the boards, what it may do there, and its assistants."""

    boards: list[str]
    can: list[str]
    assistants: list[str]


class LeadNotAllowedError(Exception):
    """A lead (or the owner, setting one up) asked for something the rules don't allow; the message says why."""


def check_lead_grant(assistant: Assistant, its_boards: list[str], boards: list[str], can: list[str]) -> None:
    """Whether the owner may make this assistant a lead of these boards, able to do these things."""
    if assistant.led_by and LEAD_LEVELS_MAX <= 1:
        raise LeadNotAllowedError(f"{assistant.name} is led by another assistant, so it can't lead (one level, for now)")
    unknown = [name for name in can if name not in LEAD_CAPABILITIES]
    if unknown:
        raise LeadNotAllowedError(f"Unknown lead capabilities: {', '.join(unknown)}")
    outside = [slug for slug in boards if slug not in its_boards]
    if outside:
        raise LeadNotAllowedError(f"{assistant.name} can only lead boards it's on, not: {', '.join(outside)}")


def check_handing_over(assistant: Assistant, lead: Assistant | None) -> None:
    """Whether the owner may put this assistant under this lead (None: under no one)."""
    if lead is None:
        return
    if not lead.lead:
        raise LeadNotAllowedError(f"{lead.name} isn't a lead")
    if lead.id == assistant.id:
        raise LeadNotAllowedError("An assistant can't lead itself")
    if assistant.lead:
        raise LeadNotAllowedError(f"{assistant.name} is a lead, so it can't be led (one level, for now)")


def check_capability(lead: Assistant, capability: str) -> None:
    if capability not in lead.lead_can:
        raise LeadNotAllowedError(f"Your lead grant doesn't let you {LEAD_CAPABILITIES[capability]}")


def summarize_lead(db: Session, lead: Assistant, its_boards: list[str]) -> LeadSummary | None:
    """For its AGENTS.md: what a lead leads now, or None when it isn't one."""
    if not lead.lead:
        return None
    return LeadSummary(boards_it_leads(lead, its_boards), lead.lead_can, [one.name for one in led_by(db, lead)])


def lead_name(db: Session, assistant: Assistant) -> str:
    """The name of the lead that manages this assistant, or "" when none does."""
    if not assistant.led_by:
        return ""
    return db.exec(select(Assistant.name).where(Assistant.id == assistant.led_by)).first() or ""


def led_by(db: Session, lead: Assistant) -> list[Assistant]:
    """Every assistant in the lead's branch of the tree, nearest first."""
    branch: list[Assistant] = []
    level = [lead.id]
    for _ in range(LEAD_LEVELS_MAX):
        level_assistants = list(db.exec(select(Assistant).where(Assistant.led_by.in_(level)).order_by(Assistant.name)))
        branch += level_assistants
        level = [one.id for one in level_assistants]
        if not level:
            break
    return branch


def find_led(db: Session, lead: Assistant, name: str) -> Assistant:
    """The assistant named, if it's in the lead's branch; otherwise why not."""
    found = next((one for one in led_by(db, lead) if one.name == name), None)
    if found is None:
        raise LeadNotAllowedError(f"You don't lead {name}: you act only on the assistants led by you (get_my_lead)")
    return found


def boards_it_leads(lead: Assistant, its_boards: Iterable[str], run_allows: Iterable[str] | None = None) -> list[str]:
    """The boards it leads now: in its grant, still its own, and (on a run that names boards) in its run."""
    allowed = set(its_boards) if run_allows is None else set(its_boards) & set(run_allows)
    return [slug for slug in lead.lead_boards if slug in allowed]


def check_boards_change(old: list[str], new: list[str], leads: list[str]) -> None:
    """A lead may add or take away only boards it leads; others stay as the owner set them."""
    outside = sorted((set(old) ^ set(new)) - set(leads))
    if outside:
        raise LeadNotAllowedError(f"You may only change boards you lead, not: {', '.join(outside)}")


def check_addons_change(lead: Assistant, old: list[str], new: list[str]) -> None:
    """A lead may give or take away only add-ons it has itself."""
    outside = sorted((set(old) ^ set(new)) - set(lead.addons))
    if outside:
        raise LeadNotAllowedError(f"You may only give or take away add-ons you have, not: {', '.join(outside)}")


def check_picks_given(lead: Assistant, picks: dict) -> None:
    """A lead gives no action more than its own pick for it: "ask" if it must ask, nothing it has off."""
    wider = action_picks.picks_wider_than(picks, lead.addon_picks)
    if wider:
        raise LeadNotAllowedError(f"You may only give actions as far as your own picks allow, not: {', '.join(wider)}")


def addons_for_led_run(lead: Assistant, assistant: Assistant) -> list[str]:
    """The add-ons a run a lead starts may use: the assistant's that the lead has too."""
    return [name for name in assistant.addons if name in lead.addons]
