from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import FarmerProfile
from app.modules.authentication.dependencies import get_current_farmer
from app.modules.farmers.schemas import FarmerProfileResponse, FarmerProfileUpdate

router = APIRouter(prefix="/farmers", tags=["farmers"])


@router.get("/me", response_model=FarmerProfileResponse)
def get_my_profile(farmer: FarmerProfile = Depends(get_current_farmer)):
    return farmer


@router.put("/me", response_model=FarmerProfileResponse)
def update_my_profile(
    payload: FarmerProfileUpdate,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(farmer, field, value)
    db.add(farmer)
    db.commit()
    db.refresh(farmer)
    return farmer
