from fastapi.testclient import TestClient

from app.core.database import get_session_factory
from app.core.security import hash_password
from app.models import User


def test_admin_rbac_and_audit_logging(client: TestClient):
    # 1. Farmer cannot access admin endpoints -> 403
    r = client.post(
        "/api/v1/auth/register",
        json={"phone": "9800000040", "password": "Password#123", "full_name": "Normal Farmer", "preferred_language": "en"},
    )
    assert r.status_code == 201
    forbidden = client.get("/api/v1/admin/audit-logs")
    assert forbidden.status_code == 403
    client.post("/api/v1/auth/logout")

    # 2. Create admin user directly in DB and log in
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        db.add(User(email="admin.test@gramsetu.local", password_hash=hash_password("AdminPass#123"), role="admin", is_demo=True))
        db.commit()
    finally:
        db.close()

    login = client.post("/api/v1/auth/login", json={"identifier": "admin.test@gramsetu.local", "password": "AdminPass#123"})
    assert login.status_code == 200

    # 3. Create scheme via admin API
    cs = client.post(
        "/api/v1/admin/schemes",
        json={
            "code": "ADMIN_CREATED_SCHEME",
            "title_translations": {"en": "Admin Scheme"},
            "description_translations": {"en": "Created via API"},
            "benefit_summary_translations": {"en": "Rs 2000"},
            "department": "Ministry of Agriculture",
            "level": "central",
            "official_url": "https://agricoop.gov.in/",
            "verification_status": "verified",
        },
    )
    assert cs.status_code == 201
    scheme_id = cs.json()["id"]

    # 4. Update scheme increments version
    us = client.put(
        f"/api/v1/admin/schemes/{scheme_id}",
        json={"change_summary": "Updated benefit", "benefit_summary_translations": {"en": "Rs 3000"}},
    )
    assert us.status_code == 200
    assert us.json()["current_version"] == 2

    # 5. Audit logs recorded
    logs = client.get("/api/v1/admin/audit-logs")
    assert logs.status_code == 200
    actions = [l["action"] for l in logs.json()]
    assert "scheme.create" in actions
    assert "scheme.update" in actions
