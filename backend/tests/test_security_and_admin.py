from io import BytesIO
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.db.supabase_store import SupabaseDataStore
from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "sec_detective.db"))
    monkeypatch.setenv("LOCAL_UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("APP_ENV", "production")
    from app.core.config import get_settings
    from app.db.repository import get_store

    get_settings.cache_clear()
    get_store.cache_clear()
    app = create_app()
    with TestClient(app) as c:
        yield c
    get_settings.cache_clear()
    get_store.cache_clear()


def _png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (80, 80), (15, 95, 195)).save(buf, format="PNG")
    return buf.getvalue()


def test_security_headers_and_production_reset_redaction(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["referrer-policy"] == "strict-origin-when-cross-origin"

    # Production mode must NOT expose reset tokens in response
    forgot = client.post("/api/auth/forgot-password", json={"email": "student@campus.demo"})
    assert forgot.status_code == 200
    assert forgot.json()["demo_reset_token"] is None


def test_upload_validation_and_safe_image_url_check(client: TestClient):
    tok = client.post("/api/auth/login", json={"email": "student@campus.demo", "password": "Detective123!"}).json()["access_token"]
    hdr = {"Authorization": f"Bearer {tok}"}

    # Reject disallowed extension
    bad_ext = client.post("/api/ai/uploads", headers=hdr, files={"files": ("payload.exe", b"MZ123", "application/octet-stream")})
    assert bad_ext.status_code == 400

    # Reject corrupted image pretending to be PNG
    bad_png = client.post("/api/ai/uploads", headers=hdr, files={"files": ("fake.png", b"not-a-real-png", "image/png")})
    assert bad_png.status_code == 400

    # Reject XSS javascript: URL in LostItemCreate
    xss_item = client.post(
        "/api/lost-items",
        headers=hdr,
        json={
            "item_name": "Keys",
            "category": "Keys",
            "description": "Blue lanyard keys",
            "colour": "Blue",
            "distinguishing_features": "Tag",
            "lost_date": "2026-12-09",
            "lost_time": "10:00",
            "location": "Library",
            "image_urls": ["javascript:alert(1)"],
        },
    )
    assert xss_item.status_code == 422

    # Valid PNG vision preview succeeds
    prev = client.post("/api/ai/analyze-preview", headers=hdr, files={"file": ("item.png", _png_bytes(), "image/png")})
    assert prev.status_code == 200
    assert "vision" in prev.json()
    assert prev.json()["image_url"].startswith("/api/uploads/")


def test_admin_weights_csv_export_moderation_and_user_toggle(client: TestClient):
    adm_tok = client.post("/api/auth/login", json={"email": "admin@campus.demo", "password": "AdminDetective123!"}).json()["access_token"]
    stu_tok = client.post("/api/auth/login", json={"email": "student@campus.demo", "password": "Detective123!"}).json()["access_token"]
    adm_hdr = {"Authorization": f"Bearer {adm_tok}"}
    stu_hdr = {"Authorization": f"Bearer {stu_tok}"}

    # Update configurable weights
    w_res = client.put(
        "/api/admin/matching-weights",
        headers=adm_hdr,
        json={
            "visual_similarity": 40,
            "description_similarity": 25,
            "distinguishing_features": 15,
            "location_compatibility": 10,
            "time_compatibility": 5,
            "category_compatibility": 5,
        },
    )
    assert w_res.status_code == 200
    assert w_res.json()["weights"]["visual_similarity"] == 40.0

    # CSV export
    csv_res = client.get("/api/admin/export-csv", headers=adm_hdr)
    assert csv_res.status_code == 200
    assert "type,report_id,item_name" in csv_res.text

    # Flag & moderate content
    flg = client.post(
        "/api/admin/flags",
        headers=stu_hdr,
        json={"report_type": "lost", "report_id": "LST-DEMO-02", "reason": "Test suspicious duplicate check"},
    )
    assert flg.status_code == 200
    flag_id = flg.json()["flag"]["flag_id"]

    mod = client.post(f"/api/admin/flags/{flag_id}/moderate", headers=adm_hdr, json={"action": "dismiss", "notes": "Reviewed"})
    assert mod.status_code == 200
    assert mod.json()["flag"]["status"] == "resolved:dismiss"


def test_supabase_datastore_adapter_unit():
    store = SupabaseDataStore("https://example.supabase.co", "secret-key")
    mock_http = MagicMock()

    post_resp = MagicMock()
    post_resp.json.return_value = [{"user_id": "U1", "name": "Alex"}]
    get_resp = MagicMock()
    get_resp.json.return_value = [{"user_id": "U1", "name": "Alex"}]
    del_resp = MagicMock()
    del_resp.json.return_value = [{"user_id": "U1"}]

    mock_http.post.return_value = post_resp
    mock_http.get.return_value = get_resp
    mock_http.delete.return_value = del_resp
    store._client = mock_http

    inserted = store.insert("users", "U1", {"name": "Alex"})
    assert inserted["user_id"] == "U1"
    fetched = store.get("users", "U1")
    assert fetched["name"] == "Alex"
    assert store.delete("users", "U1") is True
