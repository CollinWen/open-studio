"""
Model settings service: what the settings page shows for each job (the model
it uses now and the ones it could use) and the owner's pick for one. A new
embedding model reads every entry again, so search and Related compare
entries embedded by the same model.

Which model a job uses is current_models.py; the lists of models are
model_catalog.py. Used by model_settings/routes.py.
"""

from sqlmodel import Session

from app.features.entries import service as entries_service
from app.features.model_settings import model_catalog
from app.features.model_settings.current_models import JOBS, ModelJob, model_for
from app.features.model_settings.models import ModelSetting
from app.features.model_settings.schemas import ModelChoice, ModelJobOut

MODEL_ID_MAX_LENGTH = 200


class UnknownJobError(Exception):
    """No job by that name."""


class ModelNotOfferedError(Exception):
    """OpenRouter doesn't offer that model for this job."""


def list_model_jobs(db: Session) -> list[ModelJobOut]:
    return [_describe(db, job) for job in JOBS.values()]


def pick_model(db: Session, job_name: str, model: str) -> ModelJobOut:
    """Set the model a job uses; an empty one puts it back on its default."""
    job = JOBS.get(job_name)
    if job is None:
        raise UnknownJobError(job_name)
    model = model.strip()[:MODEL_ID_MAX_LENGTH]
    choices, live = model_catalog.models_for(job.needs)
    if model and live and model not in {choice_id for choice_id, _ in choices}:
        raise ModelNotOfferedError(f"OpenRouter has no {job.needs} model called {model}")
    before = model_for(job.name)
    stored = db.get(ModelSetting, job.name)
    if not model:
        if stored is not None:
            db.delete(stored)
    elif stored is None:
        db.add(ModelSetting(job=job.name, model=model))
    else:
        stored.model = model
        db.add(stored)
    db.commit()
    if job.name == "embeddings" and model_for(job.name) != before:
        entries_service.read_all_entries_again(db, only_missing=True)
    return _describe(db, job)


def _describe(db: Session, job: ModelJob) -> ModelJobOut:
    choices, live = model_catalog.models_for(job.needs)
    common = set(model_catalog.COMMON[job.needs])
    return ModelJobOut(
        job=job.name,
        explains=job.explains,
        model=model_for(job.name),
        default_model=job.default(),
        picked=db.get(ModelSetting, job.name) is not None,
        choices=[ModelChoice(id=choice_id, name=name, common=choice_id in common) for choice_id, name in choices],
        live=live,
    )
