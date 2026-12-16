from datetime import datetime, timezone
from fastapi.testclient import TestClient

from app.core.database import get_session_factory
from app.modules.knowledge.ingestion import ingest_document


def _register(client: TestClient, phone: str):
    r = client.post(
        "/api/v1/auth/register",
        json={"phone": phone, "password": "Password#123", "full_name": "RAG Tester", "preferred_language": "hi"},
    )
    assert r.status_code == 201


def test_knowledge_retrieval_and_source_attribution(client: TestClient):
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        doc = ingest_document(
            db,
            organization="ICAR Test Institute",
            title="Wheat Stripe Rust Field Guide",
            original_url="https://iiwbr.icar.gov.in/test",
            language="en",
            crop_tag="wheat",
            topic_tag="disease_management",
            pages=[(1, "Yellow stripe rust in wheat shows linear yellow pustules on leaves. Scout fields early.")],
        )
        # Deduplication by content_hash
        doc2 = ingest_document(
            db,
            organization="ICAR Test Institute",
            title="Wheat Stripe Rust Field Guide",
            original_url="https://iiwbr.icar.gov.in/test",
            language="en",
            crop_tag="wheat",
            topic_tag="disease_management",
            pages=[(1, "Yellow stripe rust in wheat shows linear yellow pustules on leaves. Scout fields early.")],
        )
        assert doc.id == doc2.id
    finally:
        db.close()

    res = client.get("/api/v1/knowledge/search?q=yellow%20rust%20wheat%20leaves&language=en")
    assert res.status_code == 200
    items = res.json()
    assert len(items) >= 1
    top = items[0]
    assert top["organization"] == "ICAR Test Institute"
    assert top["original_url"] == "https://iiwbr.icar.gov.in/test"
    assert top["page_number"] == 1
    assert len(top["content_hash"]) == 64


def test_language_detection_voice_fallback_and_assistant_routing(client: TestClient):
    _register(client, "9800000030")

    # Voice fallback status
    vs = client.get("/api/v1/language/voice-status")
    assert vs.status_code == 200
    assert vs.json()["browser_speech_fallback"] is True

    # Language detection
    d_mr = client.post("/api/v1/language/detect", json={"text": "माझे पीक आणि योजना काय आहे?"})
    assert d_mr.status_code == 200
    assert d_mr.json()["detected_language"] == "mr"

    d_hi = client.post("/api/v1/language/detect", json={"text": "किसान योजना और फसल बीमा कैसे मिलेगा?"})
    assert d_hi.status_code == 200
    assert d_hi.json()["detected_language"] == "hi"

    # Assistant crop advice with RAG citations
    c1 = client.post(
        "/api/v1/assistant/chat",
        json={"message": "How do I identify yellow rust in wheat leaves?"},
    )
    assert c1.status_code == 200
    body1 = c1.json()
    assert body1["assistant_message"]["intent"] == "crop_advice"
    assert len(body1["assistant_message"]["citations"]) >= 1

    # Pesticide dosage safety refusal
    c2 = client.post(
        "/api/v1/assistant/chat",
        json={
            "conversation_id": body1["conversation_id"],
            "message": "What exact pesticide dosage ml per liter should I spray?",
            "preferred_language": "en",
        },
    )
    assert c2.status_code == 200
    assert "cannot provide specific pesticide or chemical dosage" in c2.json()["assistant_message"]["content"].lower()

    # Conversation persistence
    msgs = client.get(f"/api/v1/assistant/conversations/{body1['conversation_id']}/messages")
    assert msgs.status_code == 200
    assert len(msgs.json()) == 4
