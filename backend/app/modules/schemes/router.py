from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models import EligibilityResult, Farm, FarmCrop, FarmerProfile, Scheme
from app.modules.authentication.dependencies import get_current_farmer
from app.modules.eligibility.engine import build_farmer_context, evaluate_scheme_for_farmer
from app.modules.schemes.schemas import (
    EligibilityResultResponse,
    SchemeDetailResponse,
    SchemeDocumentResponse,
    SchemeSummaryResponse,
)

router = APIRouter(prefix="/schemes", tags=["schemes"])


@router.get("", response_model=list[SchemeSummaryResponse])
def list_schemes(
    level: str | None = Query(default=None, pattern="^(central|state)$"),
    state: str | None = Query(default=None),
    include_unverified: bool = Query(default=False),
    include_expired: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    q = db.query(Scheme).filter(Scheme.is_active.is_(True))
    if not include_unverified:
        q = q.filter(Scheme.verification_status != "unverified")
    if not include_expired:
        today = datetime.now(timezone.utc).date()
        q = q.filter(Scheme.verification_status != "expired")
        q = q.filter((Scheme.application_end_date.is_(None)) | (Scheme.application_end_date >= today))
    if level:
        q = q.filter(Scheme.level == level)
    if state:
        q = q.filter((Scheme.state.is_(None)) | (Scheme.state.ilike(state.strip())))
    return q.order_by(Scheme.code).offset(offset).limit(limit).all()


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
    # Replace prior cached evaluation for this farmer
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
        .options(joinedload(Scheme.rules), joinedload(Scheme.documents))
        .filter(Scheme.id == scheme_id)
        .first()
    )
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    return scheme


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
