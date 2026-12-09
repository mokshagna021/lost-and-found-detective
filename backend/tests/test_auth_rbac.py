import pytest
from fastapi.testclient import TestClient

from app.core.security import hash_password, verify_password, encrypt_confidential_data, decrypt_confidential_data
from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "test_detective.db"))
    monkeypatch.setenv("LOCAL_UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("GEMINI_API_KEY", "")
    from app.core.config import get_settings
    from app.db.repository import get_store

    get_settings.cache_clear()
    get_store.cache_clear()
    app = create_app()
    with TestClient(app) as c:
        yield c
    get_settings.cache_clear()
    get_store.cache_clear()


def test_password_hashing_and_encryption():
    hashed = hash_password("MyCampusPass123!")
    assert hashed != "MyCampusPass123!"
    assert verify_password("MyCampusPass123!", hashed)
    assert not verify_password("WrongPass", hashed)

    secret = [{"question_id": "q1", "expected": "blue metro pass"}]
    enc = encrypt_confidential_data(secret)
    assert "blue metro pass" not in enc
    assert decrypt_confidential_data(enc) == secret


def test_public_admin_registration_blocked(client: TestClient):
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Evil Admin",
            "email": "evil@campus.edu",
            "password": "Password123!",
            "role": "admin",
        },
    )
    assert res.status_code == 403


def test_student_registration_login_and_rbac(client: TestClient):
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Priya Nair",
            "email": "priya@campus.edu",
            "password": "Password123!",
            "role": "student",
        },
    )
    assert reg.status_code == 200
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Student cannot access admin analytics
    admin_res = client.get("/api/admin/analytics", headers=headers)
    assert admin_res.status_code == 403

    # Student cannot submit found-item report (role separation)
    found_res = client.post(
        "/api/found-items",
        headers=headers,
        json={
            "item_name": "Keys",
            "category": "Keys",
            "description": "Silver keys",
            "colour": "Silver",
            "distinguishing_features": "Blue tag",
            "found_date": "2026-12-08",
            "found_time": "10:00",
            "location": "Library",
        },
    )
    assert found_res.status_code == 403

    # Demo admin login succeeds and can access analytics
    adm_login = client.post(
        "/api/auth/login",
        json={"email": "admin@campus.demo", "password": "AdminDetective123!"},
    )
    assert adm_login.status_code == 200
    adm_token = adm_login.json()["access_token"]
    adm_analytics = client.get("/api/admin/analytics", headers={"Authorization": f"Bearer {adm_token}"})
    assert adm_analytics.status_code == 200
