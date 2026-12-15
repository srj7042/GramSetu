from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy.orm import Session
import uuid

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import verify_signed_storage_token
from app.core.storage import storage_service
from app.models import CropDiagnosis, CropModel, ExpertEscalation, FarmerProfile, KnowledgeChunk, KnowledgeDocument
from app.modules.authentication.dependencies import get_current_farmer
from app.modules.crop_intelligence.image_checks import validate_and_process_image
from app.modules.crop_intelligence.inference import run_model_inference
from app.modules.crop_intelligence.schemas import (
    CropDiagnosisResponse,
    CropModelResponse,
    EscalateRequest,
    EscalationResponse,
)

router = APIRouter(prefix="/crop-intelligence", tags=["crop_intelligence"])


def _retrieve_crop_citations(db: Session, crop_code: str) -> list[dict]:
    rows = (
        db.query(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .filter(KnowledgeDocument.crop_tag.ilike(crop_code))
        .limit(3)
        .all()
    )
    return [
        {
            "organization": doc.organization,
            "title": doc.title,
            "original_url": doc.original_url,
            "language": doc.language,
            "page_number": chunk.page_number,
            "excerpt": chunk.content[:240],
        }
        for chunk, doc in rows
    ]


@router.get("/models", response_model=list[CropModelResponse])
def list_active_models(db: Session = Depends(get_db)):
    return db.query(CropModel).filter(CropModel.is_active.is_(True)).all()


@router.post("/analyze", response_model=CropDiagnosisResponse, status_code=status.HTTP_201_CREATED)
async def analyze_crop_image(
    crop_code: str = Form(..., min_length=2, max_length=64),
    farm_id: uuid.UUID | None = Form(default=None),
    image: UploadFile = File(...),
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    raw_bytes = await image.read()
    check = validate_and_process_image(raw_bytes, image.content_type, settings.MAX_UPLOAD_BYTES)

    if not check.passed or check.decoded_bgr is None or check.compressed_jpeg is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": check.rejection_reason, "quality_checks": check.quality_checks},
        )

    image_key = storage_service.save_bytes("crop_images", "jpg", check.compressed_jpeg)
    thumb_key = (
        storage_service.save_bytes("crop_thumbs", "jpg", check.thumbnail_jpeg)
        if check.thumbnail_jpeg
        else None
    )

    active_models = db.query(CropModel).filter(CropModel.is_active.is_(True)).all()
    outcome = run_model_inference(check.decoded_bgr, crop_code.strip(), active_models)
    citations = _retrieve_crop_citations(db, crop_code.strip())

    diagnosis = CropDiagnosis(
        farmer_id=farmer.id,
        farm_id=farm_id,
        crop_code=crop_code.strip().lower(),
        model_id=outcome.model.id if outcome.model else None,
        model_version=outcome.model.version if outcome.model else None,
        image_object_key=image_key,
        thumbnail_object_key=thumb_key,
        quality_checks=check.quality_checks,
        status=outcome.status,
        predicted_label=outcome.predicted_label,
        confidence=outcome.confidence,
        uncertainty_warning=outcome.uncertainty_warning,
        citations=citations,
    )
    db.add(diagnosis)
    db.commit()
    db.refresh(diagnosis)

    thumb_url = (
        storage_service.build_signed_url(thumb_key, str(farmer.user_id))
        if thumb_key
        else None
    )
    return CropDiagnosisResponse(
        id=diagnosis.id,
        crop_code=diagnosis.crop_code,
        model_version=diagnosis.model_version,
        status=diagnosis.status,
        predicted_label=diagnosis.predicted_label,
        confidence=diagnosis.confidence,
        uncertainty_warning=diagnosis.uncertainty_warning,
        quality_checks=diagnosis.quality_checks,
        citations=diagnosis.citations,
        thumbnail_url=thumb_url,
        created_at=diagnosis.created_at,
    )


@router.get("/history", response_model=list[CropDiagnosisResponse])
def diagnosis_history(
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(CropDiagnosis)
        .filter(CropDiagnosis.farmer_id == farmer.id)
        .order_by(CropDiagnosis.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        CropDiagnosisResponse(
            id=d.id,
            crop_code=d.crop_code,
            model_version=d.model_version,
            status=d.status,
            predicted_label=d.predicted_label,
            confidence=d.confidence,
            uncertainty_warning=d.uncertainty_warning,
            quality_checks=d.quality_checks,
            citations=d.citations,
            thumbnail_url=(
                storage_service.build_signed_url(d.thumbnail_object_key, str(farmer.user_id))
                if d.thumbnail_object_key
                else None
            ),
            created_at=d.created_at,
        )
        for d in rows
    ]


@router.delete("/history/{diagnosis_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_diagnosis(
    diagnosis_id: uuid.UUID,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    diag = (
        db.query(CropDiagnosis)
        .filter(CropDiagnosis.id == diagnosis_id, CropDiagnosis.farmer_id == farmer.id)
        .first()
    )
    if not diag:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Diagnosis record not found.")

    if diag.image_object_key:
        storage_service.delete_bytes(diag.image_object_key)
    if diag.thumbnail_object_key:
        storage_service.delete_bytes(diag.thumbnail_object_key)

    db.delete(diag)
    db.commit()


@router.post("/escalate", response_model=EscalationResponse, status_code=status.HTTP_201_CREATED)
def escalate_diagnosis(
    payload: EscalateRequest,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    diag = (
        db.query(CropDiagnosis)
        .filter(CropDiagnosis.id == payload.diagnosis_id, CropDiagnosis.farmer_id == farmer.id)
        .first()
    )
    if not diag:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Diagnosis record not found.")

    esc = ExpertEscalation(
        farmer_id=farmer.id,
        diagnosis_id=diag.id,
        farmer_notes=payload.farmer_notes,
        status="open",
    )
    db.add(esc)
    db.commit()
    db.refresh(esc)
    return esc


@router.get("/media/{object_key:path}")
def serve_signed_media(
    object_key: str,
    uid: str = Query(...),
    exp: int = Query(...),
    sig: str = Query(...),
):
    if not verify_signed_storage_token(object_key, uid, exp, sig):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or expired media signature.")
    try:
        data = storage_service.read_bytes(object_key)
    except (ValueError, FileNotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media not found.")
    return Response(content=data, media_type="image/jpeg")
