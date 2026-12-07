"""
Model settings API shapes: each job with the model it uses now and the
models it could use, and the owner's pick for one job.
"""

from pydantic import BaseModel


class ModelChoice(BaseModel):
    id: str
    name: str
    # One of the few shown first (model_catalog.COMMON).
    common: bool


class ModelJobOut(BaseModel):
    job: str
    explains: str
    # The model it uses now, and the one it uses without a pick ("" for runs: the sandbox's own).
    model: str
    default_model: str
    picked: bool
    choices: list[ModelChoice]
    # Whether OpenRouter's live list was reached; if not, choices are only the common ones.
    live: bool


class ModelPick(BaseModel):
    # An OpenRouter model id; empty puts the job back on its default.
    model: str = ""
