from datetime import date, datetime, timedelta, timezone
from fastapi.testclient import TestClient
import pytest

from app.core.database import get_session_factory
from app.models import Scheme, SchemeDocument, SchemeRule


@pytest.fixture
def seeded_schemes():
    SessionLocal = get_session_factory()
    db = SessionLocal()
    now = datetime.now(timezone.utc)
    try:
        db.query(Scheme).delete()
        db.commit()

        # 1. Verified Maharashtra scheme
        mh = Scheme(
            code="MH_TEST",
            title_translations={"en": "MH Test Scheme"},
            description_translations={"en": "Desc"},
            benefit_summary_translations={"en": "Rs 5000"},
            department="Agri Dept",
            level="state",
            state="Maharashtra",
            official_url="https://mahadbt.maharashtra.gov.in/",
            verification_status="verified",
            verified_at=now,
            current_version=1,
            is_active=True,
        )
        db.add(mh)
        db.flush()
        db.add(SchemeRule(scheme_id=mh.id, version_number=1, rule_type="inclusion", field_path="state", operator="eq", expected_value={"value": "Maharashtra"}))
        db.add(SchemeRule(scheme_id=mh.id, version_number=1, rule_type="inclusion", field_path="total_land_acres", operator="gt", expected_value={"value": 0}))
        db.add(SchemeRule(scheme_id=mh.id, version_number=1, rule_type="exclusion", field_path="farmer_category", operator="eq", expected_value={"value": "institutional"}))
        db.add(SchemeDocument(scheme_id=mh.id, code="7_12", name_translations={"en": "7/12 Extract"}, is_mandatory=True))

        # 2. Expired scheme
        exp = Scheme(
            code="EXPIRED_TEST",
            title_translations={"en": "Expired Scheme"},
            description_translations={"en": "Old"},
            benefit_summary_translations={"en": "None"},
            department="Dept",
            level="central",
            official_url="https://example.gov.in/",
            application_end_date=(now - timedelta(days=10)).date(),
            verification_status="verified",
            verified_at=now,
            current_version=1,
            is_active=True,
        )
        db.add(exp)

        # 3. Unverified scheme
        unv = Scheme(
            code="UNVERIFIED_TEST",
            title_translations={"en": "Unverified Scheme"},
            description_translations={"en": "Pending"},
            benefit_summary_translations={"en": "TBD"},
            department="Dept",
            level="central",
            official_url="https://example.gov.in/",
            verification_status="unverified",
            current_version=1,
            is_active=True,
        )
        db.add(unv)

        db.commit()
    finally:
        db.close()


def _register(client: TestClient, phone: str):
    r = client.post(
        "/api/v1/auth/register",
        json={"phone": phone, "password": "Password#123", "full_name": "Test Farmer", "preferred_language": "en"},
    )
    assert r.status_code == 201


def test_scheme_listing_excludes_expired_and_unverified(client: TestClient, seeded_schemes):
    r = client.get("/api/v1/schemes")
    assert r.status_code == 200
    codes = [s["code"] for s in r.json()]
    assert codes == ["MH_TEST"]


def test_eligibility_potential_match_missing_info_exclusion_and_lifecycle(client: TestClient, seeded_schemes):
    _register(client, "9800000010")

    # 1. Missing info (no state, no land)
    m1 = client.post("/api/v1/schemes/match")
    assert m1.status_code == 200
    mh_res = next(x for x in m1.json() if x["scheme_code"] == "MH_TEST")
    assert mh_res["status"] == "needs_information"
    assert len(mh_res["missing_information"]) == 3

    # 2. Potential match
    client.put(
        "/api/v1/farmers/me",
        json={"state": "Maharashtra", "total_land_acres": 2.0, "farmer_category": "small"},
    )
    m2 = client.post("/api/v1/schemes/match")
    mh_res2 = next(x for x in m2.json() if x["scheme_code"] == "MH_TEST")
    assert mh_res2["status"] == "potential_match"
    assert mh_res2["official_source"] == "https://mahadbt.maharashtra.gov.in/"
    assert mh_res2["scheme_version"] == 1

    # 3. Exclusion rule triggered
    client.put("/api/v1/farmers/me", json={"farmer_category": "institutional"})
    m3 = client.post("/api/v1/schemes/match")
    mh_res3 = next(x for x in m3.json() if x["scheme_code"] == "MH_TEST")
    assert mh_res3["status"] == "not_matched"
    assert len(mh_res3["failed_criteria"]) == 1

    # 4. Expired & unverified explicit check
    m4 = client.post("/api/v1/schemes/match?include_expired=true&include_unverified=true")
    by_code = {x["scheme_code"]: x for x in m4.json()}
    assert by_code["EXPIRED_TEST"]["status"] == "not_matched"
    assert by_code["UNVERIFIED_TEST"]["status"] == "requires_official_verification"
