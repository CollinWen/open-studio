"""
Assistants as YAML: every assistant written out as one assistants.yaml file, so the
owner can see (and keep) the whole setup in one place: each assistant's id,
description, manifest, whether it's active, its boards, skills (the owner's, the studio's choice and what's left out), add-ons
the owner's instructions for each add-on, its model ("" for the studio's), and its triggers (what starts a run
for it on its own, and how it should respond).

Export only, for visibility; the database stays the truth, and nothing reads
this file back in. Tokens are never in it (they're runs, issued one per
session). Strings and lists are written as JSON, which is also valid YAML,
so no YAML library is needed.
Used by assistants/routes.py (GET /api/assistants/export).
"""

import json
from datetime import datetime, timezone

from app.features.assistants.schemas import AssistantOut, TriggerOut

FORMAT_VERSION = 1


def write_assistants_yaml(assistants: list[AssistantOut], triggers: dict[str, list[TriggerOut]]) -> str:
    lines = [
        f"# Open Studio assistants, exported {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC.",
        "# For reading and keeping: the studio doesn't read this file back. No tokens are in it.",
        f"version: {FORMAT_VERSION}",
        "assistants:" if assistants else "assistants: []",
    ]
    for assistant in sorted(assistants, key=lambda one: one.name):
        lines += [
            f"  - name: {assistant.name}",
            f"    id: {json.dumps(assistant.id)}",
            f"    description: {json.dumps(assistant.description, ensure_ascii=False)}",
            f"    manifest: {json.dumps(assistant.manifest, ensure_ascii=False)}",
            f"    active: {'true' if assistant.active else 'false'}",
            f"    boards: {json.dumps(sorted(assistant.boards))}",
            f"    skills: {json.dumps(assistant.skills)}",
            f"    addons: {json.dumps(assistant.addons)}",
            f"    addon_instructions: {json.dumps(assistant.addon_instructions, ensure_ascii=False)}",
            f"    model: {json.dumps(assistant.model)}",
            f"    chosen_skills: {json.dumps([skill.name for skill in assistant.chosen_skills])}",
            f"    skills_left_out: {json.dumps(assistant.skills_left_out)}",
            "    triggers:" if triggers.get(assistant.name) else "    triggers: []",
            *(_trigger_lines(trigger) for trigger in triggers.get(assistant.name, [])),
        ]
    return "\n".join(lines) + "\n"


def _trigger_lines(trigger: TriggerOut) -> str:
    fields = trigger.model_dump(include={"kind", "boards", "from_authors", "tags", "days", "time", "instructions", "active"})
    return f"      - {json.dumps(fields, ensure_ascii=False)}"
