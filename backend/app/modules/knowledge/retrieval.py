from dataclasses import dataclass
from datetime import date, datetime
import uuid
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.modules.knowledge.embeddings import compute_embedding


@dataclass
class RetrievedChunk:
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


def retrieve_knowledge_chunks(
    db: Session,
    query: str,
    *,
    language: str | None = None,
    crop_tag: str | None = None,
    topic_tag: str | None = None,
    limit: int = 5,
    min_similarity: float = 0.05,
) -> list[RetrievedChunk]:
    q_vec = compute_embedding(query)
    vec_literal = "[" + ",".join(f"{x:.6f}" for x in q_vec) + "]"

    filters = ["kc.embedding IS NOT NULL"]
    params: dict = {"vec": vec_literal, "limit": limit}

    if language:
        filters.append("kc.language = :language")
        params["language"] = language.lower()
    if crop_tag:
        filters.append("kd.crop_tag = :crop_tag")
        params["crop_tag"] = crop_tag.lower()
    if topic_tag:
        filters.append("kd.topic_tag = :topic_tag")
        params["topic_tag"] = topic_tag.lower()

    where_clause = " AND ".join(filters)
    sql = text(
        f"""
        SELECT
            kc.id AS chunk_id,
            kd.id AS document_id,
            kd.organization,
            kd.title,
            kd.original_url,
            kd.publication_date,
            kd.verification_date,
            kc.language,
            kd.document_version,
            kc.page_number,
            kd.content_hash,
            kc.content,
            1 - (kc.embedding <=> CAST(:vec AS vector)) AS similarity
        FROM knowledge_chunks kc
        JOIN knowledge_documents kd ON kc.document_id = kd.id
        WHERE {where_clause}
        ORDER BY kc.embedding <=> CAST(:vec AS vector)
        LIMIT :limit
        """
    )

    rows = db.execute(sql, params).mappings().all()
    results = [
        RetrievedChunk(
            chunk_id=r["chunk_id"],
            document_id=r["document_id"],
            organization=r["organization"],
            title=r["title"],
            original_url=r["original_url"],
            publication_date=r["publication_date"],
            verification_date=r["verification_date"],
            language=r["language"],
            document_version=r["document_version"],
            page_number=r["page_number"],
            content_hash=r["content_hash"],
            content=r["content"],
            similarity=round(float(r["similarity"]), 4),
        )
        for r in rows
        if float(r["similarity"]) >= min_similarity
    ]
    return results
