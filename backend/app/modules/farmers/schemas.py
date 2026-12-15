import uuid
from pydantic import BaseModel, Field


class FarmerProfileResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    preferred_language: str
    state: str | None
    district: str | None
    village: str | None
    total_land_acres: float | None
    farmer_category: str | None
    irrigation_access: bool | None
    age: int | None
    gender: str | None
    occupation: str | None
    annual_income_inr: float | None
    onboarding_completed: bool

    model_config = {"from_attributes": True}


class FarmerProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    preferred_language: str | None = Field(default=None, pattern="^(en|hi|mr)$")
    state: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    village: str | None = Field(default=None, max_length=120)
    total_land_acres: float | None = Field(default=None, ge=0.0, le=10000.0)
    farmer_category: str | None = Field(default=None, pattern="^(marginal|small|semi_medium|medium|large|tenant|institutional)$")
    irrigation_access: bool | None = None
    age: int | None = Field(default=None, ge=0, le=120)
    gender: str | None = Field(default=None, pattern="^(female|male|other)$")
    occupation: str | None = Field(default=None, max_length=60)
    annual_income_inr: float | None = Field(default=None, ge=0.0)
    onboarding_completed: bool | None = None
