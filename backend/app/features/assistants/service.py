"""
Assistant service: the owner adding, changing, pausing and removing assistants
(their description, manifest, boards, skills, add-ons and the instructions
for each add-on). What starts runs for an assistant on its own is its triggers
(assistants/triggers.py); what it's doing now is its runs' status. An assistant's
skills must be in the skill catalog (skills/service.py) and its add-ons
defined (addons/service.py), so a run can always set them up. Its
instructions are shown only to the owner.

Which boards an assistant may add to is kept on each board, so setting an
assistant's boards, and removing one, go through boards/service.py. Assistants have
no token of their own: the owner issues each session's token as a run
(runs/service.py).
Every assistant can see the others (as visitors do, without the owner's
instructions), so they know whom to hand work to (assistant_server/team_tools.py,
and the teammates in each run's AGENTS.md).
Besides the skills the owner gives it, the studio chooses some for it from
its setup (skill_choice.py), again after each change to what it's for.
The owner also makes an assistant a lead (its lead grant) and hands assistants
to a lead (`led_by`), checked by lead_rules.py; turning a lead off, or removing
it, gives its assistants back to the owner. A lead acting is in lead_service.py.
Used by assistants/routes.py, comments/service.py, runs/service.py and assistant_server/.
"""

import threading

from sqlmodel import Session, col, select

from app.features.addons import service as addons_service
from app.features.assistants import lead_rules, skill_choice, triggers
from app.features.assistants.models import Assistant
from app.features.assistants.schemas import AssistantCreate, AssistantOut, AssistantUpdate
from app.features.boards import service as boards_service
from app.features.boards.models import Board
from app.features.boards.schemas import BoardUpdate
from app.features.model_settings.model_catalog import check_model
from app.features.skills import service as skills_service


# A change to any of these changes what the assistant does, so its skills are chosen again.
SETUP_FIELDS = {"description", "manifest", "boards", "addons", "addon_instructions", "lead"}


class AssistantExistsError(Exception):
    """An assistant with this name is already there."""


def list_assistants(db: Session, for_owner: bool = False) -> list[AssistantOut]:
    """Most recently seen first; assistants never seen yet at the end, newest first."""
    assistants = list(db.exec(select(Assistant).order_by(Assistant.created_at.desc())))
    seen = sorted((assistant for assistant in assistants if assistant.last_seen_at), key=lambda a: a.last_seen_at, reverse=True)
    never_seen = [assistant for assistant in assistants if not assistant.last_seen_at]
    # Read once for the whole list, not once per assistant.
    names = {assistant.id: assistant.name for assistant in assistants}
    boards = boards_service.list_boards(db)
    return [_describe(assistant, for_owner, names, boards) for assistant in [*seen, *never_seen]]


def get_assistant(db: Session, name: str) -> Assistant | None:
    return db.get(Assistant, name)


def assistant_names(db: Session) -> set[str]:
    """Every assistant's name, so a comment's @names can be checked (comments/mentions.py)."""
    return set(db.exec(select(Assistant.name)))


def teammates_of(db: Session, assistant: Assistant, boards: list[str]) -> list[AssistantOut]:
    """The other assistants signed on to any of these boards, as anyone may see them, for a run's
    AGENTS.md: who else works here, what each is for and what it can use."""
    shared = set(boards)
    others = [other for other in list_assistants(db) if other.name != assistant.name]
    return [other for other in others if shared & set(other.boards)]


def describe_assistant(db: Session, assistant: Assistant, for_owner: bool = False) -> AssistantOut:
    """The assistant as the owner sees it, or (for_owner False) as everyone else does: no instructions."""
    ids = {assistant.led_by, assistant.created_by} - {"", "owner"}
    names = dict(db.exec(select(Assistant.id, Assistant.name).where(col(Assistant.id).in_(ids))).all()) if ids else {}
    return _describe(assistant, for_owner, names, boards_service.list_boards(db))


def _describe(assistant: Assistant, for_owner: bool, names: dict[str, str], boards: list[Board]) -> AssistantOut:
    """describe_assistant, given every assistant's name by id and every board."""
    fields = assistant.model_dump()
    if not for_owner:
        fields["addon_instructions"] = {}
    fields["led_by"] = names.get(assistant.led_by, "")
    fields["created_by"] = "owner" if assistant.created_by == "owner" else names.get(assistant.created_by) or "a removed lead"
    fields["skills_choosing"] = skill_choice.is_choosing(assistant.name)
    return AssistantOut(**fields, boards=_boards_of(assistant, boards))


def assistant_boards(db: Session, assistant: Assistant) -> list[str]:
    """The boards it's signed on to (each board keeps its own list of assistants)."""
    return _boards_of(assistant, boards_service.list_boards(db))


def _boards_of(assistant: Assistant, boards: list[Board]) -> list[str]:
    return [board.slug for board in boards if assistant.name in board.assistants]


def create_assistant(db: Session, data: AssistantCreate) -> Assistant:
    if db.get(Assistant, data.name) is not None:
        raise AssistantExistsError(f"Assistant {data.name} already exists")
    skills_service.check_skill_names(data.skills)
    addons_service.check_addon_names(db, data.addons)
    assistant = Assistant(
        name=data.name,
        description=data.description,
        manifest=data.manifest,
        skills=data.skills,
        addons=list(dict.fromkeys(data.addons)),
        addon_instructions=_kept_instructions(data.addons, data.addon_instructions),
    )
    db.add(assistant)
    db.commit()
    _sign_on_to_boards(db, assistant.name, data.boards)
    db.refresh(assistant)
    skill_choice.queue_skill_choice(assistant.name)
    db.refresh(assistant)
    return assistant


def update_assistant(db: Session, assistant: Assistant, changes: AssistantUpdate) -> Assistant:
    fields = changes.model_dump(exclude_unset=True)
    if fields.get("skills"):
        skills_service.check_skill_names(fields["skills"])
    if "skills_left_out" in fields:
        fields["skills_left_out"] = list(dict.fromkeys(fields["skills_left_out"]))
    if "model" in fields:
        fields["model"] = check_model("tools", fields["model"] or "")
    choose_again = bool(SETUP_FIELDS & set(fields))
    if "addons" in fields:
        addons_service.check_addon_names(db, fields["addons"])
        fields["addons"] = list(dict.fromkeys(fields["addons"]))
    if "addons" in fields or "addon_instructions" in fields:
        fields["addon_instructions"] = _kept_instructions(
            fields.get("addons", assistant.addons), fields.get("addon_instructions", assistant.addon_instructions)
        )
    boards = fields.pop("boards", None)
    grant = {name: fields.pop(name) for name in ("lead", "lead_boards", "lead_can", "led_by") if name in fields}
    if boards is not None:
        _sign_on_to_boards(db, assistant.name, boards)
    _set_lead_grant(db, assistant, grant)
    for field, value in fields.items():
        setattr(assistant, field, value)
    db.add(assistant)
    db.commit()
    if choose_again:
        skill_choice.queue_skill_choice(assistant.name)
    db.refresh(assistant)
    return assistant


def _set_lead_grant(db: Session, assistant: Assistant, grant: dict) -> None:
    """The owner's lead settings: who leads this assistant, and whether (and how) it leads others. A
    grant first turned on leads all its boards and may do everything, until the owner unticks some."""
    if "led_by" in grant:
        lead = get_assistant(db, grant["led_by"]) if grant["led_by"] else None
        if grant["led_by"] and lead is None:
            raise lead_rules.LeadNotAllowedError(f"No assistant {grant['led_by']}")
        lead_rules.check_handing_over(assistant, lead)
        assistant.led_by = lead.id if lead else ""
    turning_on = grant.get("lead") is True and not assistant.lead
    its_boards = assistant_boards(db, assistant)
    lead_boards = grant.get("lead_boards", its_boards if turning_on and not assistant.lead_boards else assistant.lead_boards)
    lead_can = grant.get("lead_can", list(lead_rules.LEAD_CAPABILITIES) if turning_on and not assistant.lead_can else assistant.lead_can)
    if grant.get("lead", assistant.lead):
        lead_rules.check_lead_grant(assistant, its_boards, lead_boards, lead_can)
    elif assistant.lead:
        _release_led(db, assistant)
    assistant.lead = grant.get("lead", assistant.lead)
    assistant.lead_boards = list(dict.fromkeys(lead_boards))
    assistant.lead_can = [name for name in lead_rules.LEAD_CAPABILITIES if name in lead_can]


def forget_board(db: Session, slug: str) -> None:
    """A board was deleted: no lead leads it any more, and no trigger watches it. Not committed."""
    for assistant in db.exec(select(Assistant)):
        if slug in assistant.lead_boards:
            assistant.lead_boards = [one for one in assistant.lead_boards if one != slug]
            db.add(assistant)
    triggers.forget_board(db, slug)


def _release_led(db: Session, lead: Assistant) -> None:
    """The assistants a lead led go back to the owner."""
    for led in db.exec(select(Assistant).where(Assistant.led_by == lead.id)):
        led.led_by = ""
        db.add(led)


def _kept_instructions(addons: list[str], instructions: dict[str, str]) -> dict[str, str]:
    """Only instructions for add-ons it has, and only ones with words in them."""
    return {name: text.strip() for name, text in instructions.items() if name in addons and text.strip()}


# Each board keeps its own list of assistants, read, changed and written back; two changes at once
# (a lead adding two assistants to one board) would each write a list without the other's name.
_BOARD_LISTS = threading.Lock()


def _sign_on_to_boards(db: Session, name: str, slugs: list[str]) -> None:
    """Put the assistant on exactly these boards (unknown slugs are skipped)."""
    with _BOARD_LISTS:
        for board in boards_service.list_boards(db):
            db.refresh(board)  # its list as it is now, not as this session last saw it
            on = name in board.assistants
            if board.slug in slugs and not on:
                boards_service.update_board(db, board, BoardUpdate(assistants=[*board.assistants, name]))
            elif board.slug not in slugs and on:
                boards_service.update_board(db, board, BoardUpdate(assistants=[n for n in board.assistants if n != name]))


def drop_addon(db: Session, addon_name: str) -> None:
    """Take an add-on off every assistant that has it, with the owner's instructions for it, so an
    add-on defined later under the same name starts with no assistants (addons/service.py)."""
    for assistant in db.exec(select(Assistant)):
        if addon_name in assistant.addons:
            assistant.addons = [name for name in assistant.addons if name != addon_name]
            assistant.addon_instructions = {k: v for k, v in assistant.addon_instructions.items() if k != addon_name}
            db.add(assistant)
    db.commit()


def remove_assistant(db: Session, assistant: Assistant) -> None:
    """Take it off every board and forget it; its tokens stop working. What it added and
    wrote stays, signed with its name."""
    _sign_on_to_boards(db, assistant.name, [])
    triggers.remove_assistant_triggers(db, assistant.name)
    _release_led(db, assistant)
    db.delete(assistant)
    db.commit()
