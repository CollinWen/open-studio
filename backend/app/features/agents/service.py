"""
Agent service: the owner adding, changing, pausing and removing agents
(their description, manifest, boards, skills, add-ons and the instructions
for each add-on, and what wakes them), and an agent setting its own status line. An agent's
skills must be in the skill catalog (skills/service.py) and its add-ons
defined (addons/service.py), so a run can always set them up. Its
instructions are shown only to the owner.

Which boards an agent may add to is kept on each board, so setting an
agent's boards, and removing one, go through boards/service.py. Agents have
no token of their own: the owner issues each session's token as a run
(runs/service.py).
Every agent can see the others (as visitors do, without the owner's
instructions), so they know whom to hand work to (agent_server/team_tools.py,
and the teammates in each run's AGENTS.md).
Used by agents/routes.py, agent_log/service.py, runs/service.py and agent_server/.
"""

from sqlmodel import Session, select

from app.features.addons import service as addons_service
from app.features.agents.models import Agent
from app.features.agents.schemas import AgentCreate, AgentOut, AgentUpdate
from app.features.boards import service as boards_service
from app.features.boards.schemas import BoardUpdate
from app.features.skills import service as skills_service

STATUS_MAX_LENGTH = 200


class AgentExistsError(Exception):
    """An agent with this name is already there."""


def list_agents(db: Session, for_owner: bool = False) -> list[AgentOut]:
    """Most recently seen first; agents never seen yet at the end, newest first."""
    agents = list(db.exec(select(Agent).order_by(Agent.created_at.desc())))
    seen = sorted((agent for agent in agents if agent.last_seen_at), key=lambda a: a.last_seen_at, reverse=True)
    never_seen = [agent for agent in agents if not agent.last_seen_at]
    return [describe_agent(db, agent, for_owner) for agent in [*seen, *never_seen]]


def get_agent(db: Session, name: str) -> Agent | None:
    return db.get(Agent, name)


def agent_names(db: Session) -> set[str]:
    """Every agent's name, so a log line's @names can be checked (agent_log/mentions.py)."""
    return set(db.exec(select(Agent.name)))


def teammates_of(db: Session, agent: Agent, boards: list[str]) -> list[AgentOut]:
    """The other agents signed on to any of these boards, as anyone may see them, for a run's
    AGENTS.md: who else works here, what each is for and what it can use."""
    shared = set(boards)
    others = [other for other in list_agents(db) if other.name != agent.name]
    return [other for other in others if shared & set(other.boards)]


def describe_agent(db: Session, agent: Agent, for_owner: bool = False) -> AgentOut:
    """The agent as the owner sees it, or (for_owner False) as everyone else does: no instructions."""
    fields = agent.model_dump()
    if not for_owner:
        fields["addon_instructions"] = {}
    return AgentOut(**fields, boards=agent_boards(db, agent))


def agent_boards(db: Session, agent: Agent) -> list[str]:
    """The boards it's signed on to (each board keeps its own list of agents)."""
    return [board.slug for board in boards_service.list_boards(db) if agent.name in board.agents]


def create_agent(db: Session, data: AgentCreate) -> Agent:
    if db.get(Agent, data.name) is not None:
        raise AgentExistsError(f"Agent {data.name} already exists")
    skills_service.check_skill_names(data.skills)
    addons_service.check_addon_names(db, data.addons)
    agent = Agent(
        name=data.name,
        description=data.description,
        manifest=data.manifest,
        skills=data.skills,
        addons=list(dict.fromkeys(data.addons)),
        addon_instructions=_kept_instructions(data.addons, data.addon_instructions),
        wake_on=list(dict.fromkeys(data.wake_on)),
        wake_tags=_clean_tags(data.wake_tags),
    )
    db.add(agent)
    db.commit()
    _sign_on_to_boards(db, agent.name, data.boards)
    db.refresh(agent)
    return agent


def update_agent(db: Session, agent: Agent, changes: AgentUpdate) -> Agent:
    fields = changes.model_dump(exclude_unset=True)
    if fields.get("skills"):
        skills_service.check_skill_names(fields["skills"])
    if "addons" in fields:
        addons_service.check_addon_names(db, fields["addons"])
        fields["addons"] = list(dict.fromkeys(fields["addons"]))
    if "addons" in fields or "addon_instructions" in fields:
        fields["addon_instructions"] = _kept_instructions(
            fields.get("addons", agent.addons), fields.get("addon_instructions", agent.addon_instructions)
        )
    if "wake_on" in fields:
        fields["wake_on"] = list(dict.fromkeys(fields["wake_on"]))
    if "wake_tags" in fields:
        fields["wake_tags"] = _clean_tags(fields["wake_tags"])
    boards = fields.pop("boards", None)
    for field, value in fields.items():
        setattr(agent, field, value)
    db.add(agent)
    db.commit()
    if boards is not None:
        _sign_on_to_boards(db, agent.name, boards)
    db.refresh(agent)
    return agent


def _clean_tags(tags: list[str]) -> list[str]:
    return list(dict.fromkeys(tag.strip().lower() for tag in tags if tag.strip()))


def _kept_instructions(addons: list[str], instructions: dict[str, str]) -> dict[str, str]:
    """Only instructions for add-ons it has, and only ones with words in them."""
    return {name: text.strip() for name, text in instructions.items() if name in addons and text.strip()}


def _sign_on_to_boards(db: Session, name: str, slugs: list[str]) -> None:
    """Put the agent on exactly these boards (unknown slugs are skipped)."""
    for board in boards_service.list_boards(db):
        on = name in board.agents
        if board.slug in slugs and not on:
            boards_service.update_board(db, board, BoardUpdate(agents=[*board.agents, name]))
        elif board.slug not in slugs and on:
            boards_service.update_board(db, board, BoardUpdate(agents=[n for n in board.agents if n != name]))


def drop_addon(db: Session, addon_name: str) -> None:
    """Take an add-on off every agent that has it, with the owner's instructions for it, so an
    add-on defined later under the same name starts with no agents (addons/service.py)."""
    for agent in db.exec(select(Agent)):
        if addon_name in agent.addons:
            agent.addons = [name for name in agent.addons if name != addon_name]
            agent.addon_instructions = {k: v for k, v in agent.addon_instructions.items() if k != addon_name}
            db.add(agent)
    db.commit()


def remove_agent(db: Session, agent: Agent) -> None:
    """Take it off every board and forget it; its tokens stop working. What it added and
    logged stays, signed with its name."""
    _sign_on_to_boards(db, agent.name, [])
    db.delete(agent)
    db.commit()


def set_status(db: Session, agent_name: str, status: str) -> Agent:
    agent = db.get(Agent, agent_name)
    agent.status = status.strip()[:STATUS_MAX_LENGTH]
    db.add(agent)
    db.commit()
    db.refresh(agent)
    return agent
