"""
Agent service: the owner adding, changing, pausing and removing agents
(their description, manifest, boards, outside tools and skills), and an agent setting its own
status line.

Which boards an agent may add to is kept on each board, so setting an
agent's boards, and removing one, go through boards/service.py. Agents have
no token of their own: the owner issues each session's token as a run
(runs/service.py), and removing an agent finishes its live runs there.
Used by agents/routes.py, agent_log/service.py (an agent's status line) and
runs/service.py. This file and runs/service.py import each other; that works
because each calls the other only inside functions.
"""

from sqlmodel import Session, select

from app.features.agents.models import Agent
from app.features.agents.schemas import AgentCreate, AgentOut, AgentUpdate
from app.features.boards import service as boards_service
from app.features.boards.schemas import BoardUpdate
from app.features.runs import service as runs_service

STATUS_MAX_LENGTH = 200


class AgentExistsError(Exception):
    """An agent with this name is already there."""


def list_agents(db: Session) -> list[AgentOut]:
    """Most recently seen first; agents never seen yet at the end, newest first."""
    agents = list(db.exec(select(Agent).order_by(Agent.created_at.desc())))
    seen = sorted((agent for agent in agents if agent.last_seen_at), key=lambda a: a.last_seen_at, reverse=True)
    never_seen = [agent for agent in agents if not agent.last_seen_at]
    return [describe_agent(db, agent) for agent in [*seen, *never_seen]]


def get_agent(db: Session, name: str) -> Agent | None:
    return db.get(Agent, name)


def describe_agent(db: Session, agent: Agent) -> AgentOut:
    boards = [board.slug for board in boards_service.list_boards(db) if agent.name in board.agents]
    return AgentOut(**agent.model_dump(), boards=boards)


def create_agent(db: Session, data: AgentCreate) -> Agent:
    if db.get(Agent, data.name) is not None:
        raise AgentExistsError(f"Agent {data.name} already exists")
    agent = Agent(
        name=data.name, description=data.description, manifest=data.manifest, tools=data.tools, skills=data.skills
    )
    db.add(agent)
    db.commit()
    _sign_on_to_boards(db, agent.name, data.boards)
    db.refresh(agent)
    return agent


def update_agent(db: Session, agent: Agent, changes: AgentUpdate) -> Agent:
    fields = changes.model_dump(exclude_unset=True)
    boards = fields.pop("boards", None)
    for field, value in fields.items():
        setattr(agent, field, value)
    db.add(agent)
    db.commit()
    if boards is not None:
        _sign_on_to_boards(db, agent.name, boards)
    db.refresh(agent)
    return agent


def _sign_on_to_boards(db: Session, name: str, slugs: list[str]) -> None:
    """Put the agent on exactly these boards (unknown slugs are skipped)."""
    for board in boards_service.list_boards(db):
        on = name in board.agents
        if board.slug in slugs and not on:
            boards_service.update_board(db, board, BoardUpdate(agents=[*board.agents, name]))
        elif board.slug not in slugs and on:
            boards_service.update_board(db, board, BoardUpdate(agents=[n for n in board.agents if n != name]))


def remove_agent(db: Session, agent: Agent) -> None:
    """End its live runs, take it off every board and forget it. A run token names its agent
    only by name (auth/viewer.py), so ending the runs is what keeps their tokens from working
    again for a new agent given the same name. Its runs stay as finished records, and what
    it added and logged stays, signed with its name."""
    # Runs first, so that if a later step fails its tokens have already stopped.
    runs_service.finish_live_runs_of_agent(db, agent.name, "ended: its agent was removed")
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
