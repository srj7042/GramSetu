from datetime import date, datetime
import uuid
from pydantic import BaseModel, Field


class AdminSchemeRuleInput(BaseModel):
    rule_type: str = Field(..., pattern="^(inclusion|exclusion)$")
    field_path: str = Field(..., min_length=1, max_length=100)
    operator: str = Field(..., pattern="^(eq|ne|neq|gt|gte|lt|lte|in|contains_any|is_true|is_false)$")
    expected_value: dict
    description_translations: dict = Field(default_factory=dict)
    is_mandatory: bool = True


class AdminSchemeDocumentInput(BaseModel):
    code: str = Field(..., min_length=1, max_length=64)
    name_translations: dict
    notes_translations: dict = Field(default_factory=dict)
    is_mandatory: bool = True


class AdminSectorCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=64)
    name_translations: dict
    description_translations: dict = Field(default_factory=dict)
    display_order: int = 100


class AdminSchemeCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=80)
    sector_id: uuid.UUID | None = None
    title_translations: dict
    description_translations: dict
    benefit_summary_translations: dict = Field(default_factory=dict)
    department: str = Field(..., min_length=2, max_length=200)
    level: str = Field(..., pattern="^(central|state|ut)$")
    state: str | None = None
    beneficiary_types: list[str] = Field(default_factory=list)
    official_url: str = Field(..., min_length=5)
    application_start_date: date | None = None
    application_end_date: date | None = None
    verification_status: str = Field(default="verified", pattern="^(verified|unverified|expired)$")
    rules: list[AdminSchemeRuleInput] = Field(default_factory=list)
    documents: list[AdminSchemeDocumentInput] = Field(default_factory=list)


class AdminSchemeUpdate(BaseModel):
    sector_id: uuid.UUID | None = None
    title_translations: dict | None = None
    description_translations: dict | None = None
    benefit_summary_translations: dict | None = None
    beneficiary_types: list[str] | None = None
    verification_status: str | None = Field(default=None, pattern="^(verified|unverified|expired)$")
    application_end_date: date | None = None
    is_active: bool | None = None
    change_summary: str = Field(default="Administrative update", max_length=300)


class AdminCropModelCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    version: str = Field(..., min_length=1, max_length=40)
    artifact_path: str = Field(..., min_length=2)
    supported_crops: list[str]
    supported_classes: list[str]
    input_dimensions: dict = Field(default_factory=lambda: {"width": 224, "height": 224})
    preprocessing_config: dict = Field(default_factory=dict)
    label_mapping: dict = Field(default_factory=dict)
    evaluation_metrics: dict = Field(default_factory=dict)
    dataset_provenance: str
    license: str
    confidence_threshold: float = Field(default=0.65, ge=0.1, le=0.99)
    is_active: bool = False


class AdminModelStatusUpdate(BaseModel):
    is_active: bool


class AdminEscalationReview(BaseModel):
    status: str = Field(..., pattern="^(open|reviewed|closed)$")
    expert_response: str = Field(..., min_length=2, max_length=2000)


class SystemSettingUpdate(BaseModel):
    value_json: dict
    description: str | None = None


class AuditLogResponse(BaseModel):
    id: uuid.UUID
    actor_user_id: uuid.UUID | None
    action: str
    entity_type: str
    entity_id: str
    details: dict
    request_id: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
