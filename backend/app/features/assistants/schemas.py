"""
Assistant API shapes: what the owner sends to add or change an assistant, and what
anyone gets back; what a lead may change on an assistant it leads, and what it
sees of its own grant (lead_service.py). Assistants have no token of their own;
their tokens are runs (runs/schemas.py).
"""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.features.addons.schemas import AddonName

# Lowercase letters, digits and dashes, like a board's slug.
NAME_PATTERN = r"^[a-z0-9][a-z0-9-]{0,39}$"
# A skill's name: its folder in the assistant resources, e.g. "gathering-sources"; it must be
# in the skill catalog (features/skills/) when saved.
SkillName = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{0,59}$")]
# The owner's instructions for one add-on, in markdown.
Instructions = Annotated[str, StringConstraints(max_length=10_000)]
MANIFEST_MAX_LENGTH = 8000
# What can start a run for an assistant on its own (assistants/models.py AssistantTrigger).
TriggerKind = Literal["mention", "entry", "schedule"]
# A schedule's time of day, in UTC.
TIME_PATTERN = r"^([01][0-9]|2[0-3]):[0-5][0-9]$"
INSTRUCTIONS_MAX_LENGTH = 4000


class AssistantCreate(BaseModel):
    name: str = Field(pattern=NAME_PATTERN)
    description: str = ""
    # Its standing job, written into every run's prompt (assistants/models.py).
    manifest: str = Field(default="", max_length=MANIFEST_MAX_LENGTH)
    # Boards it may add to from the start; changed later on each board.
    boards: list[str] = []
    # Skills it works with, by name.
    skills: list[SkillName] = []
    # The add-ons it uses, by name, and the owner's instructions for any of them.
    addons: list[AddonName] = []
    addon_instructions: dict[AddonName, Instructions] = {}


class AssistantUpdate(BaseModel):
    """Every field is optional: only the fields sent are changed."""

    description: str | None = None
    manifest: str | None = Field(default=None, max_length=MANIFEST_MAX_LENGTH)
    # The boards it's signed on to, all at once (each board keeps its own list).
    boards: list[str] | None = None
    active: bool | None = None
    skills: list[SkillName] | None = None
    # Skills the studio must not choose for it (the owner took them off); all at once.
    skills_left_out: list[SkillName] | None = None
    # All its add-ons at once; instructions for add-ons it no longer has are dropped.
    addons: list[AddonName] | None = None
    addon_instructions: dict[AddonName, Instructions] | None = None
    # Its lead grant (assistants/lead_rules.py): turned on, the boards it leads, what it may do.
    lead: bool | None = None
    lead_boards: list[str] | None = None
    lead_can: list[str] | None = None
    # The name of the lead that manages it; "" puts it under no one (the owner).
    led_by: str | None = None


class LeadChange(BaseModel):
    """What a lead may change on an assistant it leads (lead_service.py); only the fields sent change.
    Description, manifest and skills need "change"; boards, add-ons and their instructions "give"."""

    description: str | None = None
    manifest: str | None = Field(default=None, max_length=MANIFEST_MAX_LENGTH)
    skills: list[SkillName] | None = None
    boards: list[str] | None = None
    addons: list[AddonName] | None = None
    addon_instructions: dict[AddonName, Instructions] | None = None


class ChosenSkillOut(BaseModel):
    name: str
    # One short sentence on why it suits this assistant, from the model that chose it.
    reason: str


class LessonOut(BaseModel):
    """One thing an assistant learned and saved for its own later runs (lessons.py)."""

    id: str
    text: str
    # What happened that taught it this.
    because: str
    run_id: str
    saved_at: datetime


class AssistantListed(BaseModel):
    """An assistant as a list shows it: everything but its manifest (long, and read only on its own page)."""

    name: str
    # Its own short id, shown beside its name; a later assistant given the same name gets another.
    id: str
    description: str
    active: bool
    # Skills the owner gave it by hand, by name.
    skills: list[str]
    # Skills the studio chose for it from its setup (assistants/skill_choice.py), each with why;
    # when they were chosen, whether a new choice is under way, and what the owner left out.
    chosen_skills: list[ChosenSkillOut]
    skills_chosen_at: datetime | None
    skills_choosing: bool = False
    skills_left_out: list[str]
    # The add-ons it uses, by name.
    addons: list[str]
    # The owner's instructions for its add-ons. Only the owner sees them; everyone else gets {}.
    addon_instructions: dict[str, str]
    # What it has learned, in its own words. Only the owner sees it; everyone else gets [].
    lessons: list[LessonOut]
    last_seen_at: datetime | None
    created_at: datetime
    # Boards it's signed on to (from each board's assistants list).
    boards: list[str]
    # Its lead grant: whether it's a lead now, the boards it leads and what it may do there.
    lead: bool
    lead_boards: list[str]
    lead_can: list[str]
    # The name of the lead that manages it ("" for none), and who made it ("owner" or a lead's name).
    led_by: str
    created_by: str


class AssistantOut(AssistantListed):
    """An assistant in full, its manifest included."""

    manifest: str


class LeadAssistant(AssistantOut):
    """An assistant a lead leads, as get_my_lead shows it: with its triggers and what its live runs say."""

    triggers: list["TriggerOut"]
    doing_now: list[str]


class LeadOut(BaseModel):
    """A lead's own grant as it stands now, the assistants it leads, and the limits its runs work within."""

    name: str
    # The boards it leads now: in its grant, still its own, and reached by this run.
    boards: list[str]
    # What it may do, each with what that means.
    can: dict[str, str]
    # What it may not do, of the capabilities a lead can be given.
    cannot: dict[str, str]
    # The add-ons it may give (its own).
    addons: list[str]
    assistants: list[LeadAssistant]
    # How long a run it starts lasts, how many it may start for one assistant a day, how deep
    # hand-offs may go and how deep this run already is.
    run_minutes: int
    runs_per_day: int
    depth_max: int
    depth: int



class TriggerCreate(BaseModel):
    """A condition that starts a run for the assistant on its own, and how it should respond."""

    kind: TriggerKind
    # Only on these boards (of the assistant's own); empty: any of its boards.
    boards: list[str] = []
    # For a mention or a new entry: only from these writers ("owner", assistant names); empty: anyone.
    from_authors: list[str] = []
    # For a new entry: only with one of these tags; empty: any.
    tags: list[str] = []
    # For a schedule: the days (0 is Monday) and the time of day, in UTC.
    days: list[Annotated[int, Field(ge=0, le=6)]] = []
    time: str = Field(default="", pattern=f"(^$)|{TIME_PATTERN}")
    instructions: str = Field(default="", max_length=INSTRUCTIONS_MAX_LENGTH)
    active: bool = True


class TriggerUpdate(BaseModel):
    """Every field is optional: only the fields sent are changed. Its kind stays."""

    boards: list[str] | None = None
    from_authors: list[str] | None = None
    tags: list[str] | None = None
    days: list[Annotated[int, Field(ge=0, le=6)]] | None = None
    time: str | None = Field(default=None, pattern=f"(^$)|{TIME_PATTERN}")
    instructions: str | None = Field(default=None, max_length=INSTRUCTIONS_MAX_LENGTH)
    active: bool | None = None


class TriggerOut(BaseModel):
    id: str
    assistant: str
    kind: str
    boards: list[str]
    from_authors: list[str]
    tags: list[str]
    days: list[int]
    time: str
    instructions: str
    active: bool
    last_fired_at: datetime | None
    created_at: datetime


LeadAssistant.model_rebuild()
