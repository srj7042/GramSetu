from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, status
import httpx
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models import (
    AuditLog,
    CropModel,
    ExpertEscalation,
    Scheme,
    SchemeDocument,
    SchemeRule,
    SchemeVersion,
    Sector,
    SystemSetting,
    User,
)
from app.modules.administration.schemas import (
    AdminCropModelCreate,
    AdminEscalationReview,
    AdminModelStatusUpdate,
    AdminSchemeCreate,
    AdminSchemeRuleInput,
    AdminSchemeUpdate,
    AdminSectorCreate,
    AuditLogResponse,
    SystemSettingUpdate,
)
from app.modules.authentication.dependencies import require_admin
from app.modules.crop_intelligence.schemas import CropModelResponse, EscalationResponse
from app.modules.schemes.router import serialize_scheme
from app.modules.schemes.schemas import SchemeRuleResponse, SchemeSummaryResponse, SectorResponse

router = APIRouter(prefix="/admin", tags=["administration"])


def _log_audit(
    db: Session,
    request: Request,
    actor: User,
    action: str,
    entity_type: str,
    entity_id: str,
    details: dict,
) -> None:
    db.add(
        AuditLog(
            actor_user_id=actor.id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
            request_id=getattr(request.state, "request_id", None),
        )
    )


@router.post("/sectors", response_model=SectorResponse, status_code=status.HTTP_201_CREATED)
def create_sector(
    payload: AdminSectorCreate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    code = payload.code.strip().lower()
    if db.query(Sector).filter(Sector.code == code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Sector code already exists.")
    sector = Sector(
        code=code,
        name_translations=payload.name_translations,
        description_translations=payload.description_translations,
        display_order=payload.display_order,
        is_active=True,
    )
    db.add(sector)
    db.flush()
    _log_audit(db, request, admin, "sector.create", "sector", str(sector.id), {"code": code})
    db.commit()
    db.refresh(sector)
    return sector


@router.post("/schemes", response_model=SchemeSummaryResponse, status_code=status.HTTP_201_CREATED)
def create_scheme(
    payload: AdminSchemeCreate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if db.query(Scheme).filter(Scheme.code == payload.code.strip()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Scheme code already exists.")

    now = datetime.now(timezone.utc)
    scheme = Scheme(
        code=payload.code.strip(),
        sector_id=payload.sector_id,
        title_translations=payload.title_translations,
        description_translations=payload.description_translations,
        benefit_summary_translations=payload.benefit_summary_translations,
        department=payload.department.strip(),
        level=payload.level,
        state=payload.state.strip() if payload.state else None,
        beneficiary_types=payload.beneficiary_types,
        official_url=payload.official_url.strip(),
        application_start_date=payload.application_start_date,
        application_end_date=payload.application_end_date,
        verification_status=payload.verification_status,
        verified_at=now if payload.verification_status == "verified" else None,
        current_version=1,
        is_active=True,
    )
    db.add(scheme)
    db.flush()

    db.add(
        SchemeVersion(
            scheme_id=scheme.id,
            version_number=1,
            snapshot={"code": scheme.code, "verification_status": scheme.verification_status, "level": scheme.level},
            change_summary="Created by admin",
            changed_by_user_id=admin.id,
        )
    )
    for r in payload.rules:
        db.add(SchemeRule(scheme_id=scheme.id, version_number=1, **r.model_dump()))
    for d in payload.documents:
        db.add(SchemeDocument(scheme_id=scheme.id, **d.model_dump()))

    _log_audit(db, request, admin, "scheme.create", "scheme", str(scheme.id), {"code": scheme.code})
    db.commit()
    scheme = db.query(Scheme).options(joinedload(Scheme.sector)).filter(Scheme.id == scheme.id).first()
    return serialize_scheme(scheme)


@router.post("/schemes/{scheme_id}/verify-source", response_model=SchemeSummaryResponse)
def verify_scheme_source(
    scheme_id: uuid.UUID,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    scheme = db.query(Scheme).options(joinedload(Scheme.sector)).filter(Scheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    now = datetime.now(timezone.utc)
    try:
        with httpx.Client(timeout=6.0, follow_redirects=True) as client:
            resp = client.head(scheme.official_url)
            if resp.status_code in (403, 405):
                resp = client.get(scheme.official_url)
        scheme.source_last_checked_at = now
        scheme.source_check_http_status = resp.status_code
        if 200 <= resp.status_code < 400:
            scheme.source_check_status = "reachable"
            scheme.source_check_notes = f"Official URL responded with HTTP {resp.status_code}."
        else:
            scheme.source_check_status = "http_error"
            scheme.source_check_notes = f"Official URL returned HTTP {resp.status_code}; manual verification required."
    except httpx.HTTPError as exc:
        scheme.source_last_checked_at = now
        scheme.source_check_http_status = None
        scheme.source_check_status = "unreachable"
        scheme.source_check_notes = f"Source check failed ({type(exc).__name__}); verify manually."

    _log_audit(
        db,
        request,
        admin,
        "scheme.verify_source",
        "scheme",
        str(scheme.id),
        {"status": scheme.source_check_status, "http_status": scheme.source_check_http_status},
    )
    db.commit()
    db.refresh(scheme)
    return serialize_scheme(scheme)


@router.put("/schemes/{scheme_id}", response_model=SchemeSummaryResponse)
def update_scheme(
    scheme_id: uuid.UUID,
    payload: AdminSchemeUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    updates = payload.model_dump(exclude_unset=True, exclude={"change_summary"})
    for k, v in updates.items():
        setattr(scheme, k, v)
    if payload.verification_status == "verified":
        scheme.verified_at = datetime.now(timezone.utc)

    scheme.current_version += 1
    db.add(
        SchemeVersion(
            scheme_id=scheme.id,
            version_number=scheme.current_version,
            snapshot={"code": scheme.code, "verification_status": scheme.verification_status, "is_active": scheme.is_active},
            change_summary=payload.change_summary,
            changed_by_user_id=admin.id,
        )
    )
    _log_audit(db, request, admin, "scheme.update", "scheme", str(scheme.id), {"version": scheme.current_version})
    db.commit()
    scheme = db.query(Scheme).options(joinedload(Scheme.sector)).filter(Scheme.id == scheme.id).first()
    return serialize_scheme(scheme)


@router.post("/schemes/{scheme_id}/rules", response_model=SchemeRuleResponse, status_code=status.HTTP_201_CREATED)
def add_scheme_rule(
    scheme_id: uuid.UUID,
    payload: AdminSchemeRuleInput,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    rule = SchemeRule(scheme_id=scheme.id, version_number=scheme.current_version, **payload.model_dump())
    db.add(rule)
    db.flush()
    _log_audit(db, request, admin, "scheme_rule.create", "scheme_rule", str(rule.id), {"scheme_id": str(scheme.id)})
    db.commit()
    db.refresh(rule)
    return rule


@router.get("/models", response_model=list[CropModelResponse])
def list_all_models(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(CropModel).order_by(CropModel.created_at.desc()).all()


@router.post("/models", response_model=CropModelResponse, status_code=status.HTTP_201_CREATED)
def register_model(
    payload: AdminCropModelCreate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    model = CropModel(**payload.model_dump())
    db.add(model)
    db.flush()
    _log_audit(db, request, admin, "crop_model.register", "crop_model", str(model.id), {"name": model.name, "version": model.version})
    db.commit()
    db.refresh(model)
    return model


@router.patch("/models/{model_id}/status", response_model=CropModelResponse)
def set_model_status(
    model_id: uuid.UUID,
    payload: AdminModelStatusUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    model = db.query(CropModel).filter(CropModel.id == model_id).first()
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found.")
    model.is_active = payload.is_active
    _log_audit(db, request, admin, "crop_model.status", "crop_model", str(model.id), {"is_active": payload.is_active})
    db.commit()
    db.refresh(model)
    return model


@router.get("/escalations", response_model=list[EscalationResponse])
def list_escalations(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(ExpertEscalation).order_by(ExpertEscalation.created_at.desc()).all()


@router.patch("/escalations/{esc_id}", response_model=EscalationResponse)
def review_escalation(
    esc_id: uuid.UUID,
    payload: AdminEscalationReview,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    esc = db.query(ExpertEscalation).filter(ExpertEscalation.id == esc_id).first()
    if not esc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Escalation not found.")
    esc.status = payload.status
    esc.expert_response = payload.expert_response
    esc.reviewed_by_user_id = admin.id
    esc.reviewed_at = datetime.now(timezone.utc)
    _log_audit(db, request, admin, "escalation.review", "expert_escalation", str(esc.id), {"status": payload.status})
    db.commit()
    db.refresh(esc)
    return esc


@router.get("/settings")
def get_settings_list(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(SystemSetting).order_by(SystemSetting.key).all()
    return [{"key": r.key, "value_json": r.value_json, "description": r.description} for r in rows]


@router.put("/settings/{key}")
def update_setting(
    key: str,
    payload: SystemSettingUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        setting = SystemSetting(key=key, value_json=payload.value_json, description=payload.description)
        db.add(setting)
    else:
        setting.value_json = payload.value_json
        if payload.description is not None:
            setting.description = payload.description
    _log_audit(db, request, admin, "setting.update", "system_setting", key, {"value_json": payload.value_json})
    db.commit()
    return {"key": setting.key, "value_json": setting.value_json, "description": setting.description}


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def list_audit_logs(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
