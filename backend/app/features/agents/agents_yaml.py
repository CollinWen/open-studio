"""
Agents as YAML: every agent written out as one agents.yaml file, so the
owner can see (and keep) the whole setup in one place: each agent's id,
description, manifest, whether it's active, its boards, skills, add-ons
the owner's instructions for each add-on, and its triggers (what starts a run
for it on its own, and how it should respond).

Export only, for visibility; the database stays the truth, and nothing reads
this file back in. Tokens are never in it (they're runs, issued one per
session). Strings and lists are written as JSON, which is also valid YAML,
so no YAML library is needed.
Used by agents/routes.py (GET /api/agents/export).
"""

import json
from datetime import datetime, timezone

from app.features.agents.schemas import AgentOut, TriggerOut

FORMAT_VERSION = 1


def write_agents_yaml(agents: list[AgentOut], triggers: dict[str, list[TriggerOut]]) -> str:
    lines = [
        f"# Open Studio agents, exported {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC.",
        "# For reading and keeping: the studio doesn't read this file back. No tokens are in it.",
        f"version: {FORMAT_VERSION}",
        "agents:" if agents else "agents: []",
    ]
    for agent in sorted(agents, key=lambda one: one.name):
        lines += [
            f"  - name: {agent.name}",
            f"    id: {json.dumps(agent.id)}",
            f"    description: {json.dumps(agent.description, ensure_ascii=False)}",
            f"    manifest: {json.dumps(agent.manifest, ensure_ascii=False)}",
            f"    active: {'true' if agent.active else 'false'}",
            f"    boards: {json.dumps(sorted(agent.boards))}",
            f"    skills: {json.dumps(agent.skills)}",
            f"    addons: {json.dumps(agent.addons)}",
            f"    addon_instructions: {json.dumps(agent.addon_instructions, ensure_ascii=False)}",
            "    triggers:" if triggers.get(agent.name) else "    triggers: []",
            *(_trigger_lines(trigger) for trigger in triggers.get(agent.name, [])),
        ]
    return "\n".join(lines) + "\n"


def _trigger_lines(trigger: TriggerOut) -> str:
    fields = trigger.model_dump(include={"kind", "boards", "from_authors", "tags", "days", "time", "instructions", "active"})
    return f"      - {json.dumps(fields, ensure_ascii=False)}"
