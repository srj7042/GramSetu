from datetime import datetime
import uuid
from pydantic import BaseModel, Field


class CropModelResponse(BaseModel):
    id: uuid.UUID
    name: str
    version: str
    supported_crops: list[str]
    supported_classes: list[str]
    input_dimensions: dict
    evaluation_metrics: dict
    dataset_provenance: str
    license: str
    confidence_threshold: float
    is_active: bool

    model_config = {"from_attributes": True}


class CropDiagnosisResponse(BaseModel):
    id: uuid.UUID
    crop_code: str
    model_version: str | None
    status: str
    predicted_label: str | None
    confidence: float | None
    uncertainty_warning: str | None
    quality_checks: dict
    citations: list[dict]
    thumbnail_url: str | None = None
    created_at: datetime


class EscalateRequest(BaseModel):
    diagnosis_id: uuid.UUID
    farmer_notes: str | None = Field(default=None, max_length=1000)


class EscalationResponse(BaseModel):
    id: uuid.UUID
    diagnosis_id: uuid.UUID
    farmer_notes: str | None
    status: str
    expert_response: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
