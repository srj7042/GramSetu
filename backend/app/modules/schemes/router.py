from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models import EligibilityResult, Farm, FarmCrop, FarmerProfile, Scheme, Sector
from app.modules.authentication.dependencies import get_current_farmer
from app.modules.eligibility.engine import build_farmer_context, evaluate_scheme_for_farmer
from app.modules.schemes.schemas import (
    EligibilityResultResponse,
    SchemeDetailResponse,
    SchemeDocumentResponse,
    SchemeSummaryResponse,
    SectorResponse,
)

router = APIRouter(prefix="/schemes", tags=["schemes"])


def serialize_scheme(s: Scheme) -> SchemeSummaryResponse:
    return SchemeSummaryResponse(
        id=s.id,
        code=s.code,
        sector_id=s.sector_id,
        sector_code=s.sector.code if s.sector else None,
        sector_names=s.sector.name_translations if s.sector else None,
        title_translations=s.title_translations,
        description_translations=s.description_translations,
        benefit_summary_translations=s.benefit_summary_translations,
        department=s.department,
        level=s.level,
        state=s.state,
        beneficiary_types=s.beneficiary_types or [],
        official_url=s.official_url,
        application_start_date=s.application_start_date,
        application_end_date=s.application_end_date,
        verification_status=s.verification_status,
        verified_at=s.verified_at,
        source_last_checked_at=s.source_last_checked_at,
        source_check_status=s.source_check_status,
        source_check_http_status=s.source_check_http_status,
        source_check_notes=s.source_check_notes,
        current_version=s.current_version,
        is_active=s.is_active,
    )


@router.get("/sectors", response_model=list[SectorResponse])
def list_sectors(db: Session = Depends(get_db)):
    return (
        db.query(Sector)
        .filter(Sector.is_active.is_(True))
        .order_by(Sector.display_order.asc(), Sector.code.asc())
        .all()
    )


@router.get("/beneficiary-types", response_model=list[str])
def list_beneficiary_types(db: Session = Depends(get_db)):
    rows = db.query(Scheme.beneficiary_types).filter(Scheme.is_active.is_(True)).all()
    types: set[str] = set()
    for (btypes,) in rows:
        for b in (btypes or []):
            types.add(str(b))
    return sorted(types)


@router.get("", response_model=list[SchemeSummaryResponse])
def list_schemes(
    sector: str | None = Query(default=None),
    level: str | None = Query(default=None, pattern="^(central|state|ut)$"),
    state: str | None = Query(default=None),
    beneficiary_type: str | None = Query(default=None),
    q: str | None = Query(default=None),
    include_unverified: bool = Query(default=False),
    include_expired: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Scheme).options(joinedload(Scheme.sector)).filter(Scheme.is_active.is_(True))
    if not include_unverified:
        query = query.filter(Scheme.verification_status != "unverified")
    if not include_expired:
        today = datetime.now(timezone.utc).date()
        query = query.filter(Scheme.verification_status != "expired")
        query = query.filter((Scheme.application_end_date.is_(None)) | (Scheme.application_end_date >= today))
    if sector:
        query = query.join(Sector, Scheme.sector_id == Sector.id).filter(Sector.code == sector.strip().lower())
    if level:
        query = query.filter(Scheme.level == level)
    if state:
        query = query.filter((Scheme.state.is_(None)) | (Scheme.state.ilike(state.strip())))

    schemes = query.order_by(Scheme.code).all()

    if beneficiary_type:
        bt = beneficiary_type.strip().lower()
        schemes = [s for s in schemes if bt in [str(x).lower() for x in (s.beneficiary_types or [])]]
    if q:
        needle = q.strip().lower()
        schemes = [
            s
            for s in schemes
            if needle in s.code.lower()
            or needle in s.department.lower()
            or any(needle in str(v).lower() for v in (s.title_translations or {}).values())
            or any(needle in str(v).lower() for v in (s.description_translations or {}).values())
        ]

    return [serialize_scheme(s) for s in schemes[offset : offset + limit]]


@router.get("/eligibility-results", response_model=list[EligibilityResultResponse])
def get_saved_eligibility_results(
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    results = (
        db.query(EligibilityResult, Scheme)
        .join(Scheme, EligibilityResult.scheme_id == Scheme.id)
        .filter(EligibilityResult.farmer_id == farmer.id)
        .order_by(EligibilityResult.evaluated_at.desc())
        .all()
    )
    return [
        EligibilityResultResponse(
            scheme_id=s.id,
            scheme_code=s.code,
            scheme_title=s.title_translations,
            scheme_version=er.scheme_version,
            verification_status=s.verification_status,
            verification_date=s.verified_at,
            official_source=s.official_url,
            status=er.status,
            matching_criteria=er.matching_criteria,
            failed_criteria=er.failed_criteria,
            missing_information=er.missing_information,
            next_recommended_action=er.next_recommended_action,
            evaluated_at=er.evaluated_at,
        )
        for er, s in results
    ]


@router.post("/match", response_model=list[EligibilityResultResponse])
def match_schemes(
    include_unverified: bool = Query(default=False),
    include_expired: bool = Query(default=False),
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farms = (
        db.query(Farm)
        .options(joinedload(Farm.farm_crops).joinedload(FarmCrop.crop))
        .filter(Farm.farmer_id == farmer.id)
        .all()
    )
    context = build_farmer_context(farmer, farms)

    q = db.query(Scheme).options(joinedload(Scheme.rules)).filter(Scheme.is_active.is_(True))
    if not include_unverified:
        q = q.filter(Scheme.verification_status != "unverified")
    if not include_expired:
        q = q.filter(Scheme.verification_status != "expired")
    schemes = q.order_by(Scheme.code).all()

    now = datetime.now(timezone.utc)
    db.query(EligibilityResult).filter(EligibilityResult.farmer_id == farmer.id).delete()

    responses: list[EligibilityResultResponse] = []
    for scheme in schemes:
        out = evaluate_scheme_for_farmer(scheme, scheme.rules, context, today=now.date())
        er = EligibilityResult(
            farmer_id=farmer.id,
            scheme_id=scheme.id,
            scheme_version=scheme.current_version,
            status=out.status,
            matching_criteria=out.matching_criteria,
            failed_criteria=out.failed_criteria,
            missing_information=out.missing_information,
            next_recommended_action=out.next_recommended_action,
            evaluated_at=now,
        )
        db.add(er)
        responses.append(
            EligibilityResultResponse(
                scheme_id=scheme.id,
                scheme_code=scheme.code,
                scheme_title=scheme.title_translations,
                scheme_version=scheme.current_version,
                verification_status=scheme.verification_status,
                verification_date=scheme.verified_at,
                official_source=scheme.official_url,
                status=out.status,
                matching_criteria=out.matching_criteria,
                failed_criteria=out.failed_criteria,
                missing_information=out.missing_information,
                next_recommended_action=out.next_recommended_action,
                evaluated_at=now,
            )
        )
    db.commit()
    return responses


@router.get("/{scheme_id}", response_model=SchemeDetailResponse)
def get_scheme_detail(scheme_id: uuid.UUID, db: Session = Depends(get_db)):
    scheme = (
        db.query(Scheme)
        .options(
            joinedload(Scheme.sector),
            joinedload(Scheme.rules),
            joinedload(Scheme.documents),
            joinedload(Scheme.versions),
        )
        .filter(Scheme.id == scheme_id)
        .first()
    )
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    base = serialize_scheme(scheme)
    return SchemeDetailResponse(
        **base.model_dump(),
        rules=scheme.rules,
        documents=scheme.documents,
        versions=sorted(scheme.versions, key=lambda v: v.version_number, reverse=True),
    )


@router.get("/{scheme_id}/documents", response_model=list[SchemeDocumentResponse])
def get_scheme_documents(scheme_id: uuid.UUID, db: Session = Depends(get_db)):
    scheme = (
        db.query(Scheme)
        .options(joinedload(Scheme.documents))
        .filter(Scheme.id == scheme_id)
        .first()
    )
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    return scheme.documents
