import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models import Crop, Farm, FarmCrop, FarmerProfile
from app.modules.authentication.dependencies import get_current_farmer
from app.modules.farms.schemas import (
    FarmCreate,
    FarmCropCreate,
    FarmCropResponse,
    FarmCropUpdate,
    FarmResponse,
    FarmUpdate,
)

router = APIRouter(prefix="/farms", tags=["farms"])


def _serialize_farm(farm: Farm) -> FarmResponse:
    crops = [
        FarmCropResponse(
            id=fc.id,
            farm_id=fc.farm_id,
            crop_id=fc.crop_id,
            crop_code=fc.crop.code if fc.crop else None,
            crop_names=fc.crop.name_translations if fc.crop else None,
            growth_stage=fc.growth_stage,
            sowing_date=fc.sowing_date,
            area_acres=fc.area_acres,
            is_active=fc.is_active,
        )
        for fc in farm.farm_crops
    ]
    return FarmResponse(
        id=farm.id,
        farmer_id=farm.farmer_id,
        name=farm.name,
        area_acres=farm.area_acres,
        soil_type=farm.soil_type,
        irrigation_type=farm.irrigation_type,
        state=farm.state,
        district=farm.district,
        village=farm.village,
        crops=crops,
    )


def _get_owned_farm(farm_id: uuid.UUID, farmer: FarmerProfile, db: Session) -> Farm:
    farm = (
        db.query(Farm)
        .options(joinedload(Farm.farm_crops).joinedload(FarmCrop.crop))
        .filter(Farm.id == farm_id, Farm.farmer_id == farmer.id)
        .first()
    )
    if not farm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm not found.")
    return farm


@router.get("", response_model=list[FarmResponse])
def list_farms(farmer: FarmerProfile = Depends(get_current_farmer), db: Session = Depends(get_db)):
    farms = (
        db.query(Farm)
        .options(joinedload(Farm.farm_crops).joinedload(FarmCrop.crop))
        .filter(Farm.farmer_id == farmer.id)
        .order_by(Farm.created_at.desc())
        .all()
    )
    return [_serialize_farm(f) for f in farms]


@router.post("", response_model=FarmResponse, status_code=status.HTTP_201_CREATED)
def create_farm(
    payload: FarmCreate,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farm = Farm(
        farmer_id=farmer.id,
        name=payload.name.strip(),
        area_acres=payload.area_acres,
        soil_type=payload.soil_type,
        irrigation_type=payload.irrigation_type,
        state=payload.state or farmer.state,
        district=payload.district or farmer.district,
        village=payload.village or farmer.village,
    )
    db.add(farm)
    db.commit()
    db.refresh(farm)
    return _serialize_farm(_get_owned_farm(farm.id, farmer, db))


@router.put("/{farm_id}", response_model=FarmResponse)
def update_farm(
    farm_id: uuid.UUID,
    payload: FarmUpdate,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farm = _get_owned_farm(farm_id, farmer, db)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(farm, k, v)
    db.add(farm)
    db.commit()
    return _serialize_farm(_get_owned_farm(farm.id, farmer, db))


@router.delete("/{farm_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_farm(
    farm_id: uuid.UUID,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farm = _get_owned_farm(farm_id, farmer, db)
    db.delete(farm)
    db.commit()


@router.post("/{farm_id}/crops", response_model=FarmCropResponse, status_code=status.HTTP_201_CREATED)
def add_farm_crop(
    farm_id: uuid.UUID,
    payload: FarmCropCreate,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farm = _get_owned_farm(farm_id, farmer, db)
    crop = db.query(Crop).filter(Crop.id == payload.crop_id, Crop.is_active.is_(True)).first()
    if not crop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Crop not found in catalogue.")

    fc = FarmCrop(
        farm_id=farm.id,
        crop_id=crop.id,
        growth_stage=payload.growth_stage,
        sowing_date=payload.sowing_date,
        area_acres=payload.area_acres,
        is_active=True,
    )
    db.add(fc)
    db.commit()
    db.refresh(fc)
    return FarmCropResponse(
        id=fc.id,
        farm_id=fc.farm_id,
        crop_id=fc.crop_id,
        crop_code=crop.code,
        crop_names=crop.name_translations,
        growth_stage=fc.growth_stage,
        sowing_date=fc.sowing_date,
        area_acres=fc.area_acres,
        is_active=fc.is_active,
    )


@router.patch("/{farm_id}/crops/{farm_crop_id}", response_model=FarmCropResponse)
def update_farm_crop(
    farm_id: uuid.UUID,
    farm_crop_id: uuid.UUID,
    payload: FarmCropUpdate,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    _get_owned_farm(farm_id, farmer, db)
    fc = (
        db.query(FarmCrop)
        .options(joinedload(FarmCrop.crop))
        .filter(FarmCrop.id == farm_crop_id, FarmCrop.farm_id == farm_id)
        .first()
    )
    if not fc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm crop not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(fc, k, v)
    db.add(fc)
    db.commit()
    db.refresh(fc)
    return FarmCropResponse(
        id=fc.id,
        farm_id=fc.farm_id,
        crop_id=fc.crop_id,
        crop_code=fc.crop.code if fc.crop else None,
        crop_names=fc.crop.name_translations if fc.crop else None,
        growth_stage=fc.growth_stage,
        sowing_date=fc.sowing_date,
        area_acres=fc.area_acres,
        is_active=fc.is_active,
    )
