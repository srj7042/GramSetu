from datetime import date, datetime
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import KnowledgeDocument, User
from app.modules.authentication.dependencies import require_admin
from app.modules.knowledge.ingestion import extract_pages_from_pdf, ingest_document, normalize_text
from app.modules.knowledge.retrieval import retrieve_knowledge_chunks

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


class KnowledgeDocumentResponse(BaseModel):
    id: uuid.UUID
    organization: str
    title: str
    original_url: str
    publication_date: date | None
    verification_date: datetime
    language: str
    document_version: str
    content_hash: str
    crop_tag: str | None
    topic_tag: str | None

    model_config = {"from_attributes": True}


class KnowledgeSearchResult(BaseModel):
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    organization: str
    title: str
    original_url: str
    publication_date: date | None
    verification_date: datetime
    language: str
    document_version: str
    page_number: int | None
    content_hash: str
    content: str
    similarity: float


class TextIngestRequest(BaseModel):
    organization: str = Field(..., min_length=2, max_length=200)
    title: str = Field(..., min_length=2, max_length=300)
    original_url: str = Field(..., min_length=5)
    language: str = Field(..., pattern="^(en|hi|mr)$")
    document_version: str = Field(default="1.0", max_length=40)
    publication_date: date | None = None
    crop_tag: str | None = Field(default=None, max_length=64)
    topic_tag: str | None = Field(default=None, max_length=64)
    content: str = Field(..., min_length=20)


@router.get("/sources", response_model=list[KnowledgeDocumentResponse])
def list_sources(
    language: str | None = Query(default=None),
    crop_tag: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(KnowledgeDocument)
    if language:
        q = q.filter(KnowledgeDocument.language == language.lower())
    if crop_tag:
        q = q.filter(KnowledgeDocument.crop_tag == crop_tag.lower())
    return q.order_by(KnowledgeDocument.verification_date.desc()).all()


@router.get("/search", response_model=list[KnowledgeSearchResult])
def search_knowledge(
    q: str = Query(..., min_length=2, max_length=500),
    language: str | None = Query(default=None),
    crop_tag: str | None = Query(default=None),
    topic_tag: str | None = Query(default=None),
    limit: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
):
    return retrieve_knowledge_chunks(
        db,
        q,
        language=language,
        crop_tag=crop_tag,
        topic_tag=topic_tag,
        limit=limit,
    )


@router.post("/ingest/text", response_model=KnowledgeDocumentResponse, status_code=status.HTTP_201_CREATED)
def ingest_text_source(
    payload: TextIngestRequest,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return ingest_document(
        db,
        organization=payload.organization,
        title=payload.title,
        original_url=payload.original_url,
        language=payload.language,
        document_version=payload.document_version,
        publication_date=payload.publication_date,
        crop_tag=payload.crop_tag,
        topic_tag=payload.topic_tag,
        pages=[(1, normalize_text(payload.content))],
    )


@router.post("/ingest/pdf", response_model=KnowledgeDocumentResponse, status_code=status.HTTP_201_CREATED)
async def ingest_pdf_source(
    organization: str = Form(...),
    title: str = Form(...),
    original_url: str = Form(...),
    language: str = Form(...),
    document_version: str = Form("1.0"),
    crop_tag: str | None = Form(default=None),
    topic_tag: str | None = Form(default=None),
    file: UploadFile = File(...),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    if not raw.startswith(b"%PDF"):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid PDF file.")
    pages = extract_pages_from_pdf(raw)
    if not pages:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="No extractable text found in PDF.")
    return ingest_document(
        db,
        organization=organization,
        title=title,
        original_url=original_url,
        language=language,
        document_version=document_version,
        crop_tag=crop_tag,
        topic_tag=topic_tag,
        pages=pages,
    )
