"""
Guide templates: the text a new add-on's guide starts from, so every add-on
explains itself the same way, under the same four headings: what it is,
what it's for, how it works, what to watch. The owner edits it on the
add-ons page; it goes into each run's AGENTS.md under the add-on's name.

A sandbox add-on's guide is kept with the rest of it, in sandbox_addons.py.
Used by addons/service.py.
"""

from app.features.addons.sandbox_addons import SANDBOX_ADDONS

# What the common Composio toolkits are for, to start a guide with. Others say so plainly.
TOOLKIT_USES: dict[str, str] = {
    "gmail": "reading, searching and drafting email",
    "outlook": "reading, searching and drafting email",
    "googlecalendar": "reading the calendar and proposing events",
    "googledrive": "finding and reading files in Drive",
    "googledocs": "reading and writing documents",
    "notion": "reading and writing pages in Notion",
    "slack": "reading and posting messages in Slack",
    "linear": "reading and filing issues in Linear",
    "github": "reading repositories, issues and pull requests",
    "exa": "searching the web and reading pages",
}

COMPOSIO_GUIDE = """**What it is:** {service}, through Composio, as the account the owner connected.
**Use it for:** {use}.
**How it works:** list_addon_tools shows its tools and what each takes; call_addon_tool runs one. You never need its keys, and Composio refuses anything the owner's policy there blocks.
**Watch:** say what you did in your run's log, so the owner can follow it."""


def write_default_guide(kind: str, service: str) -> str:
    if kind == "sandbox":
        return SANDBOX_ADDONS[service].guide
    use = TOOLKIT_USES.get(service, f"whatever the owner says {service} is for here")
    return COMPOSIO_GUIDE.format(service=service, use=use)
