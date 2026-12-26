"""
Add-on check: whether every add-on a run has comes with something that works in
its harness. One that doesn't (web in Pi without a shell, a Composio add-on
nobody has connected) leaves the assistant to make up what it couldn't look up,
so such a run isn't started.

Used by runs/service.py when a run is started on the launcher and when a sandbox
asks for its setup. What each sandbox add-on turns on is in addons/sandbox_addons.py.
"""

from app.features.addons.models import Addon
from app.features.addons.sandbox_addons import SANDBOX_ADDONS

HARNESS_NAMES = {"pi": "Pi", "claude_code": "Claude Code"}


def explain_addons_that_cannot_work(addons: list[Addon], harness: str) -> str:
    """What's wrong and how to fix it, a sentence per add-on; empty when they all work."""
    has_shell = any(addon.kind == "sandbox" and addon.service == "code" for addon in addons)
    problems = []
    for addon in addons:
        if addon.kind != "sandbox":
            if not addon.account:
                problems.append(f"{addon.name} isn't connected yet: connect it on the add-ons page, or take it off.")
        elif not has_shell and not SANDBOX_ADDONS[addon.service].tools.get(harness):
            problems.append(
                f"{addon.name} does nothing in {HARNESS_NAMES.get(harness, harness)} without a shell: "
                f"give the code add-on too, or take {addon.name} off."
            )
    return " ".join(problems)
