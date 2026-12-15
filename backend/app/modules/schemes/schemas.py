from datetime import date, datetime
import uuid
from pydantic import BaseModel


class SectorResponse(BaseModel):
    id: uuid.UUID
    code: str
    name_translations: dict
    description_translations: dict
    display_order: int

    model_config = {"from_attributes": True}


class SchemeDocumentResponse(BaseModel):
    id: uuid.UUID
    code: str
    name_translations: dict
    notes_translations: dict
    is_mandatory: bool

    model_config = {"from_attributes": True}


class SchemeRuleResponse(BaseModel):
    id: uuid.UUID
    version_number: int
    rule_type: str
    field_path: str
    operator: str
    expected_value: dict
    description_translations: dict
    is_mandatory: bool

    model_config = {"from_attributes": True}


class SchemeVersionResponse(BaseModel):
    id: uuid.UUID
    version_number: int
    snapshot: dict
    change_summary: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class SchemeSummaryResponse(BaseModel):
    id: uuid.UUID
    code: str
    sector_id: uuid.UUID | None = None
    sector_code: str | None = None
    sector_names: dict | None = None
    title_translations: dict
    description_translations: dict
    benefit_summary_translations: dict
    department: str
    level: str
    state: str | None
    beneficiary_types: list[str] = []
    official_url: str
    application_start_date: date | None
    application_end_date: date | None
    verification_status: str
    verified_at: datetime | None
    source_last_checked_at: datetime | None = None
    source_check_status: str | None = None
    source_check_http_status: int | None = None
    source_check_notes: str | None = None
    current_version: int
    is_active: bool

    model_config = {"from_attributes": True}


class SchemeDetailResponse(SchemeSummaryResponse):
    rules: list[SchemeRuleResponse] = []
    documents: list[SchemeDocumentResponse] = []
    versions: list[SchemeVersionResponse] = []


class EligibilityResultResponse(BaseModel):
    scheme_id: uuid.UUID
    scheme_code: str
    scheme_title: dict
    scheme_version: int
    verification_status: str
    verification_date: datetime | None
    official_source: str
    status: str
    matching_criteria: list[dict]
    failed_criteria: list[dict]
    missing_information: list[dict]
    next_recommended_action: str
    evaluated_at: datetime
