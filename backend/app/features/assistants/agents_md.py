"""
AGENTS.md: what an assistant has, written for the assistant itself, so it knows
before it starts what it can use, where it is and how. One section per
add-on (where it comes from, the actions picked for it when it runs through
the studio, its guide, then the owner's instructions for this assistant), then its skills, its boards, its teammates (the other assistants on
those boards: what each is for and can use, and how to address one) and how
to reach the studio.
Pi reads AGENTS.md on its own when it starts; Claude Code gets the same
text as CLAUDE.md.

A lead's says what it leads and may do there; an assistant with a lead names it.
It opens with the assistant's name and id. Each run's sandbox gets it, narrowed
to that run's boards and add-ons (runs/sandbox_setup.py); the assistant window
shows the same text as a preview.
"""

from app.features.addons.schemas import AddonOut
from app.features.assistants.lead_rules import LEAD_CAPABILITIES, LeadSummary
from app.features.assistants.schemas import AssistantOut
from app.features.runs.schemas import ALL_BOARDS

# Pi reaches these only through its shell, which only the code add-on gives; Claude Code has its own.
NEEDS_A_SHELL_IN_PI = {
    "web": "This run has no code add-on, so in Pi there is no web tool; Claude Code has WebSearch and WebFetch.",
    "github": "This run has no code add-on, so in Pi there is no git; Claude Code may run git and gh repo create.",
}


def write_agents_md(
    assistant: str,
    assistant_id: str,
    description: str,
    boards: list[str],
    addons: list[AddonOut],
    instructions: dict[str, str],
    skills: list[str],
    teammates: list[AssistantOut],
    leading: LeadSummary | None = None,
    lead: str = "",
    picks: dict | None = None,
) -> str:
    sections = [
        f"# What you have, {assistant} ({assistant_id})",
        description.strip() or "An assistant working for an Open Studio.",
        "This lists everything you can use on this run. You have nothing else: if you need more, "
        "ask the owner (ask_question) and carry on with what you have.",
        "## Add-ons",
        *(_addon_section(addon, instructions.get(addon.name, ""), addons, (picks or {}).get(addon.name) or {}) for addon in addons),
        *([] if addons else ["None on this run."]),
        "## Skills",
        f"{', '.join(skills)}. Your harness lists them; load one when its kind of work comes up.",
        "## Boards",
        _boards_line(boards),
        *(["## You lead", _leading_section(leading)] if leading else []),
        *(["## Your lead", _lead_line(lead)] if lead else []),
        "## Your teammates",
        _teammates_section(teammates),
        "## The studio",
        "- Its tools are already connected (the MCP server \"open-studio\"). Add-on tools that run "
        "through the studio: `list_addon_tools`, then `call_addon_tool` (every call is recorded for the owner).\n"
        "- Without MCP: `$OPEN_STUDIO_API_URL/api`, with `Authorization: Bearer $OPEN_STUDIO_TOKEN`.\n"
        "- Your run is `$OPEN_STUDIO_RUN`: `get_my_run` shows its boards, add-ons and when it ends.",
    ]
    return "\n\n".join(sections) + "\n"


def _addon_section(addon: AddonOut, instructions: str, addons: list[AddonOut], picks: dict[str, str]) -> str:
    parts = [f"### {addon.name}", _where_it_comes_from(addon, addons)]
    if addon.kind != "sandbox":
        parts.append(_picks_line(picks))
    parts.append(addon.guide.strip())
    if instructions.strip():
        parts.append(f"**The owner's instructions for you:**\n\n{instructions.strip()}")
    return "\n\n".join(part for part in parts if part)


def _where_it_comes_from(addon: AddonOut, addons: list[AddonOut]) -> str:
    if addon.kind == "sandbox":
        has_shell = any(other.kind == "sandbox" and other.service == "code" for other in addons)
        if addon.service in NEEDS_A_SHELL_IN_PI and not has_shell:
            return f"*Your sandbox's own {addon.service} tools. {NEEDS_A_SHELL_IN_PI[addon.service]}*"
        return f"*Your sandbox's own {addon.service} tools.*"
    if addon.kind == "studio":
        return f"*The studio's own {addon.service}, run by the studio for you.*"
    if addon.account:
        return f"*{addon.service}, through the studio (Composio), as the account the owner connected.*"
    return f"*{addon.service}, through the studio (Composio). Not connected yet: its tools won't work until the owner connects it.*"


def _picks_line(picks: dict[str, str]) -> str:
    """The actions the owner picked for this assistant; everything else is off."""
    if not picks:
        return "Nothing picked for you yet: every action is off until the owner picks it on your page."
    now = [tool for tool, pick in picks.items() if pick == "on"]
    ask = [tool for tool, pick in picks.items() if pick == "ask"]
    lines = [*([f"You may call: {', '.join(now)}."] if now else []),
             *([f"Needs the owner's approval first: {', '.join(ask)}."] if ask else []),
             "Everything else is off."]
    return " ".join(lines)


def _teammates_section(teammates: list[AssistantOut]) -> str:
    how = (
        "To hand one of them work or ask them something, write @name in a comment on the entry it's "
        "about (`comment_on_entry`), saying what you want back; answer a comment with `reply_to`. At "
        "the start, `read_comments(mentioning=\"<your name>\")` shows what was handed to you. `list_assistants` has "
        "their full manifests."
    )
    if not teammates:
        return f"No other assistants share your boards yet. {how}"
    rows = [_teammate_line(assistant) for assistant in teammates]
    return "\n".join(rows) + f"\n\n{how}"


def _teammate_line(assistant: AssistantOut) -> str:
    uses = ", ".join(assistant.addons) or "the studio only"
    paused = " Paused: it reads only." if not assistant.active else ""
    what = assistant.description.strip() or _first_line(assistant.manifest) or "No description yet."
    return f"- **@{assistant.name}** ({', '.join(assistant.boards)}): {what} Uses: {uses}. Skills: {', '.join(assistant.skills) or 'the base ones'}.{paused}"


def _first_line(text: str) -> str:
    return next((line.strip() for line in text.splitlines() if line.strip()), "")


def _leading_section(leading: LeadSummary) -> str:
    may = "\n".join(f"- `{name}`: {LEAD_CAPABILITIES[name]}" for name in leading.can) or "- nothing yet: the owner has unticked it all"
    whom = ", ".join(f"@{name}" for name in leading.assistants) or "no one yet"
    return (
        f"The owner made you a lead of {', '.join(leading.boards) or 'no boards (yet)'}. There you may:\n{may}\n\n"
        f"You lead: {whom}. Load the leading-assistants skill before you change anything; `get_my_lead` "
        "shows your grant, your assistants and the limits as they stand now."
    )


def _lead_line(lead: str) -> str:
    return (
        f"@{lead} leads you: it may change your settings and start your runs, as the owner allows it. "
        "Treat what it hands you as you would a teammate's, within your manifest; the owner has the final say."
    )


def _boards_line(boards: list[str]) -> str:
    if boards == [ALL_BOARDS]:
        return "Every board you're signed on to (`list_boards` shows them). Read each one's brief first."
    if not boards:
        return "None: you can read the studio, but not add to it."
    return f"You may add to and comment on: {', '.join(boards)}. Read each one's brief first."
