from datetime import date
import uuid
from pydantic import BaseModel, Field


class FarmCropCreate(BaseModel):
    crop_id: uuid.UUID
    growth_stage: str | None = Field(default=None, max_length=80)
    sowing_date: date | None = None
    area_acres: float | None = Field(default=None, gt=0, le=10000)


class FarmCropUpdate(BaseModel):
    growth_stage: str | None = Field(default=None, max_length=80)
    sowing_date: date | None = None
    area_acres: float | None = Field(default=None, gt=0, le=10000)
    is_active: bool | None = None


class FarmCropResponse(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    crop_id: uuid.UUID
    crop_code: str | None = None
    crop_names: dict | None = None
    growth_stage: str | None
    sowing_date: date | None
    area_acres: float | None
    is_active: bool

    model_config = {"from_attributes": True}


class FarmCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    area_acres: float = Field(..., gt=0, le=10000)
    soil_type: str | None = Field(default=None, max_length=80)
    irrigation_type: str | None = Field(default=None, max_length=80)
    state: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    village: str | None = Field(default=None, max_length=120)


class FarmUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    area_acres: float | None = Field(default=None, gt=0, le=10000)
    soil_type: str | None = Field(default=None, max_length=80)
    irrigation_type: str | None = Field(default=None, max_length=80)
    state: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    village: str | None = Field(default=None, max_length=120)


class FarmResponse(BaseModel):
    id: uuid.UUID
    farmer_id: uuid.UUID
    name: str
    area_acres: float
    soil_type: str | None
    irrigation_type: str | None
    state: str | None
    district: str | None
    village: str | None
    crops: list[FarmCropResponse] = []

    model_config = {"from_attributes": True}
