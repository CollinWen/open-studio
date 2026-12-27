"""
Model settings endpoints (owner only):

  GET /api/model-settings          each job that uses a model, the model it uses now and the ones it could use
  PUT /api/model-settings/{job}    pick a job's model ({"model": ""} puts it back on its default)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.auth.owner_auth import require_owner
from app.database import get_db
from app.features.model_settings.model_catalog import ModelNotOfferedError
from app.features.model_settings import service
from app.features.model_settings.schemas import ModelJobOut, ModelPick

router = APIRouter(prefix="/model-settings", tags=["model settings"], dependencies=[Depends(require_owner)])


@router.get("", response_model=list[ModelJobOut])
def list_model_jobs(db: Session = Depends(get_db)):
    return service.list_model_jobs(db)


@router.put("/{job}", response_model=ModelJobOut)
def pick_model(job: str, pick: ModelPick, db: Session = Depends(get_db)):
    try:
        return service.pick_model(db, job, pick.model)
    except service.UnknownJobError:
        raise HTTPException(status_code=404, detail=f"No job called {job}")
    except ModelNotOfferedError as error:
        raise HTTPException(status_code=400, detail=str(error))
