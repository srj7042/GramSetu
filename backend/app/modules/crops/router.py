import uuid
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Crop, LanguageCatalogue

router = APIRouter(tags=["catalogue"])


class CropResponse(BaseModel):
    id: uuid.UUID
    code: str
    name_translations: dict
    season: str | None
    category: str | None

    model_config = {"from_attributes": True}


class LanguageResponse(BaseModel):
    id: uuid.UUID
    code: str
    name_english: str
    name_native: str
    script: str
    ui_strings: dict
    speech_supported: bool

    model_config = {"from_attributes": True}


@router.get("/crops", response_model=list[CropResponse])
def list_crops(db: Session = Depends(get_db)):
    return db.query(Crop).filter(Crop.is_active.is_(True)).order_by(Crop.code).all()


@router.get("/languages", response_model=list[LanguageResponse])
def list_languages(db: Session = Depends(get_db)):
    return (
        db.query(LanguageCatalogue)
        .filter(LanguageCatalogue.is_active.is_(True))
        .order_by(LanguageCatalogue.code)
        .all()
    )
