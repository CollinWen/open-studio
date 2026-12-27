"""
Pi setup: how a run starts in Pi (the pi coding agent, npm
@earendil-works/pi-coding-agent 1.6 or later) inside the run's folder: its
AGENTS.md at the top (Pi reads it on its own), its skills in .pi/skills/,
the studio's MCP server in .pi/mcp.json (its tools declared to the model
directly, the token read from OPEN_STUDIO_TOKEN only when Pi starts), then
one pass in print mode that may use only the run's tools: read, grep, find
and ls always, bash, edit and write with the code add-on, and the studio's
own tools. Which tools each add-on turns on is in addons/sandbox_addons.py,
shared with Claude Code.

Pi's model key (OPENROUTER_API_KEY) stays where the sandbox keeps it, in its
environment: it belongs to the harness, not to the run. Its model is the
owner's pick for runs on the settings page (an OpenRouter id, passed with
--provider openrouter); with none, Pi's own settings in ~/.pi/agent decide. Pi only reads a folder's .pi/ when it's trusted,
hence --approve. Pi has no web tool of its own, so the web add-on reaches
the web through bash (with the code add-on), or a Composio add-on searches.
In print mode Pi says nothing until it's done, so where the sandbox keeps a
log (OPEN_STUDIO_STREAM set, by sandbox/start-run.sh) it prints each step as a
line of JSON instead, which sandbox/bin/studio-log makes readable.
Used by sandbox_setup.py; claude_code_setup.py is the same for Claude Code.
"""

import json
import shlex

from app.features.addons.sandbox_addons import harness_tools

PROGRAM = "pi"
SKILLS_FOLDER = ".pi/skills"
# Pi reads this from the folder it starts in, as context.
CONTEXT_FILE = "AGENTS.md"
MCP_SERVER_NAME = "open-studio"
# Pi names a server's tools mcp__<server>__<tool>, with "-" written as "_".
STUDIO_TOOLS = "mcp__open_studio__*"
TOOLS_ALWAYS = ("read", "grep", "find", "ls")


def config_files(mcp_url: str) -> dict[str, str]:
    """The files Pi reads from the run's folder, besides the skills."""
    server = {
        "url": mcp_url,
        "headers": {"Authorization": "Bearer ${OPEN_STUDIO_TOKEN}"},
        "exposure": "direct",
        "description": "Open Studio: the boards, entries, log and run you work on",
    }
    return {".pi/mcp.json": json.dumps({"mcpServers": {MCP_SERVER_NAME: server}}, indent=2) + "\n"}


def allowed_tools(services: list[str]) -> list[str]:
    """Pi's tools for a run whose add-ons allow these of the sandbox's own (sandbox_addons.py)."""
    return [*TOOLS_ALWAYS, *harness_tools("pi", services), STUDIO_TOOLS]


def start_command(prompt_file: str, mcp_url: str, services: list[str], model: str = "", pictures: str = "") -> str:
    """The shell command that starts the assistant in Pi, from inside the run's folder, on this
    OpenRouter model (or Pi's own default when empty). The pictures in the folder `pictures` are attached
    to the prompt (@path); Pi leaves a note in their place for a model that can't see."""
    tools = ",".join(allowed_tools(services))
    # OpenRouter ids have a slash ("anthropic/claude-haiku-5.5"), so the provider is named apart.
    on_model = f"--provider openrouter --model {shlex.quote(model)} " if model else ""
    # Their names are the studio's own (run_pictures.py), so they have no spaces to split on.
    attached = f"$(ls -d {pictures}/* 2>/dev/null | sed 's/^/@/') " if pictures else ""
    return f'exec pi --approve --print ${{OPEN_STUDIO_STREAM:+--mode json}} {on_model}--tools {shlex.quote(tools)} {attached}"$(cat {shlex.quote(prompt_file)})"'
