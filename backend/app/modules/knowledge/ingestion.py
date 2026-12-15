from datetime import date, datetime, timezone
import hashlib
import io
import re
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.models import KnowledgeChunk, KnowledgeDocument
from app.modules.knowledge.embeddings import compute_embedding


def normalize_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(text: str, max_chars: int = 550, overlap: int = 80) -> list[str]:
    clean = normalize_text(text)
    if not clean:
        return []
    sentences = re.split(r"(?<=[.!?।])\s+", clean)
    chunks: list[str] = []
    current = ""
    for sent in sentences:
        if len(current) + len(sent) + 1 <= max_chars:
            current = f"{current} {sent}".strip()
        else:
            if current:
                chunks.append(current)
            tail = current[-overlap:] if overlap > 0 and len(current) > overlap else ""
            current = f"{tail} {sent}".strip()
            while len(current) > max_chars:
                chunks.append(current[:max_chars])
                current = current[max_chars - overlap :].strip()
    if current:
        chunks.append(current)
    return chunks


def extract_pages_from_pdf(pdf_bytes: bytes) -> list[tuple[int, str]]:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages: list[tuple[int, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        txt = normalize_text(page.extract_text() or "")
        if txt:
            pages.append((idx, txt))
    return pages


def ingest_document(
    db: Session,
    *,
    organization: str,
    title: str,
    original_url: str,
    language: str,
    document_version: str = "1.0",
    publication_date: date | None = None,
    crop_tag: str | None = None,
    topic_tag: str | None = None,
    pages: list[tuple[int | None, str]],
) -> KnowledgeDocument:
    full_text = "\n".join(p[1] for p in pages)
    content_hash = hashlib.sha256(f"{title}:{full_text}".encode("utf-8")).hexdigest()

    existing = db.query(KnowledgeDocument).filter_by(content_hash=content_hash).first()
    if existing:
        return existing

    doc = KnowledgeDocument(
        organization=organization.strip(),
        title=title.strip(),
        original_url=original_url.strip(),
        publication_date=publication_date,
        verification_date=datetime.now(timezone.utc),
        language=language.strip().lower(),
        document_version=document_version.strip(),
        content_hash=content_hash,
        crop_tag=crop_tag.strip().lower() if crop_tag else None,
        topic_tag=topic_tag.strip().lower() if topic_tag else None,
    )
    db.add(doc)
    db.flush()

    chunk_idx = 0
    for page_no, page_text in pages:
        for c_text in chunk_text(page_text):
            db.add(
                KnowledgeChunk(
                    document_id=doc.id,
                    chunk_index=chunk_idx,
                    page_number=page_no,
                    content=c_text,
                    language=doc.language,
                    embedding=compute_embedding(c_text),
                    metadata_json={"crop_tag": doc.crop_tag, "topic_tag": doc.topic_tag},
                )
            )
            chunk_idx += 1

    db.commit()
    db.refresh(doc)
    return doc
