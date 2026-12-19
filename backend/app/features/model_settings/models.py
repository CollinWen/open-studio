"""
Model setting table: the model the owner picked for one of the studio's jobs
(tags, skills, pictures, embeddings, runs, texting, voice). A job with no row uses its default from
config.py, so only the owner's picks are stored.
"""

from sqlmodel import Field, SQLModel


class ModelSetting(SQLModel, table=True):
    # One of current_models.JOBS: "tags", "skills", "pictures", "embeddings", "runs", "texting" or "voice".
    job: str = Field(primary_key=True)
    # An OpenRouter model id, e.g. "google/gemini-2.5-flash-lite".
    model: str
