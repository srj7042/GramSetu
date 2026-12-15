from fastapi.testclient import TestClient


def _register_farmer(client: TestClient, phone: str, full_name: str, password: str = "StrongPass#123"):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "phone": phone,
            "password": password,
            "full_name": full_name,
            "preferred_language": "hi",
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_auth_lifecycle_and_httponly_cookie(client: TestClient):
    data = _register_farmer(client, "9800000001", "Sita Devi")
    assert data["full_name"] == "Sita Devi"
    assert "gramsetu_session" in client.cookies

    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["phone"] == "9800000001"

    logout_resp = client.post("/api/v1/auth/logout")
    assert logout_resp.status_code == 200

    me_after = client.get("/api/v1/auth/me")
    assert me_after.status_code == 401

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": "9800000001", "password": "StrongPass#123"},
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["full_name"] == "Sita Devi"


def test_farmer_profile_farm_creation_and_isolation(client: TestClient):
    # Farmer A registers and creates a farm + crop
    _register_farmer(client, "9800000002", "Farmer Alpha")
    prof_resp = client.put(
        "/api/v1/farmers/me",
        json={
            "state": "Maharashtra",
            "district": "Pune",
            "village": "Baramati",
            "total_land_acres": 4.0,
            "farmer_category": "small",
            "irrigation_access": True,
            "onboarding_completed": True,
        },
    )
    assert prof_resp.status_code == 200
    assert prof_resp.json()["state"] == "Maharashtra"

    farm_resp = client.post(
        "/api/v1/farms",
        json={"name": "East Field", "area_acres": 2.5, "soil_type": "Black", "irrigation_type": "Drip"},
    )
    assert farm_resp.status_code == 201
    farm_id = farm_resp.json()["id"]

    crops_resp = client.get("/api/v1/crops")
    assert crops_resp.status_code == 200
    wheat_id = crops_resp.json()[0]["id"]

    fc_resp = client.post(
        f"/api/v1/farms/{farm_id}/crops",
        json={"crop_id": wheat_id, "growth_stage": "vegetative", "area_acres": 2.0},
    )
    assert fc_resp.status_code == 201
    assert fc_resp.json()["crop_code"] == "wheat"

    # Farmer B logs in and tries to access/modify/delete Farmer A's farm
    client.post("/api/v1/auth/logout")
    _register_farmer(client, "9800000003", "Farmer Beta")

    list_b = client.get("/api/v1/farms")
    assert list_b.status_code == 200
    assert list_b.json() == []

    put_b = client.put(f"/api/v1/farms/{farm_id}", json={"name": "Hijacked"})
    assert put_b.status_code == 404

    del_b = client.delete(f"/api/v1/farms/{farm_id}")
    assert del_b.status_code == 404
