from fastapi.testclient import TestClient

from app.core.database import get_session_factory
from app.core.security import hash_password
from app.models import Scheme, Sector, User
from scripts.seed_multi_sector import seed_multi_sector


def test_multi_sector_filtering_and_dynamic_sector_creation(client: TestClient):
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        db.query(Scheme).delete()
        db.query(Sector).delete()
        db.commit()
        seed_multi_sector(db)
        db.commit()

        db.add(User(email="admin.ms@gramsetu.local", password_hash=hash_password("AdminPass#123"), role="admin", is_demo=True))
        db.commit()
    finally:
        db.close()

    # 1. All 15 sectors returned dynamically
    sec_resp = client.get("/api/v1/schemes/sectors")
    assert sec_resp.status_code == 200
    assert len(sec_resp.json()) == 15

    # 2. Filter by sector=education & level=ut
    ut_edu = client.get("/api/v1/schemes?sector=education&level=ut")
    assert ut_edu.status_code == 200
    codes = [s["code"] for s in ut_edu.json()]
    assert "DELHI_UT_MERIT_SCHOLARSHIP" in codes

    # 3. Filter by beneficiary_type=entrepreneur
    ent = client.get("/api/v1/schemes?beneficiary_type=entrepreneur")
    assert ent.status_code == 200
    assert any(s["code"] == "PM_MUDRA" for s in ent.json())

    # 4. Unverified schemes hidden by default, shown with warning flag when requested
    default_list = client.get("/api/v1/schemes")
    assert all(s["code"] != "UNVERIFIED_DRAFT_SCHEME" for s in default_list.json())
    with_unv = client.get("/api/v1/schemes?include_unverified=true")
    assert any(s["code"] == "UNVERIFIED_DRAFT_SCHEME" for s in with_unv.json())

    # 5. Admin can add a 16th sector dynamically without code changes
    login = client.post("/api/v1/auth/login", json={"identifier": "admin.ms@gramsetu.local", "password": "AdminPass#123"})
    assert login.status_code == 200
    new_sec = client.post(
        "/api/v1/admin/sectors",
        json={"code": "disaster_relief", "name_translations": {"en": "Disaster Relief"}, "display_order": 16},
    )
    assert new_sec.status_code == 201
    assert len(client.get("/api/v1/schemes/sectors").json()) == 16
