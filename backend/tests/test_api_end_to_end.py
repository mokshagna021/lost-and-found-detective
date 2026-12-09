from io import BytesIO
from PIL import Image
import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "e2e_detective.db"))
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


def _make_png_bytes(color=(30, 30, 35)) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (120, 90), color).save(buf, format="PNG")
    return buf.getvalue()


def test_full_hackathon_recovery_workflow(client: TestClient):
    # 1. Login as Student, Finder, Admin
    s_tok = client.post("/api/auth/login", json={"email": "student@campus.demo", "password": "Detective123!"}).json()["access_token"]
    f_tok = client.post("/api/auth/login", json={"email": "finder@campus.demo", "password": "Detective123!"}).json()["access_token"]
    a_tok = client.post("/api/auth/login", json={"email": "admin@campus.demo", "password": "AdminDetective123!"}).json()["access_token"]

    s_hdr = {"Authorization": f"Bearer {s_tok}"}
    f_hdr = {"Authorization": f"Bearer {f_tok}"}
    a_hdr = {"Authorization": f"Bearer {a_tok}"}

    # 2. Student uploads image and submits Lost Item
    up_s = client.post("/api/ai/uploads", headers=s_hdr, files={"files": ("keychain.png", _make_png_bytes((20, 90, 200)), "image/png")})
    assert up_s.status_code == 200
    lost_imgs = up_s.json()["image_urls"]

    lost_res = client.post(
        "/api/lost-items",
        headers=s_hdr,
        json={
            "item_name": "Brass Keys on Cyan Lanyard",
            "category": "Keys",
            "description": "Two brass dorm keys attached to a bright cyan robotics club lanyard",
            "brand": "Yale",
            "colour": "Cyan",
            "distinguishing_features": "Cyan robotics lanyard, miniature compass charm",
            "lost_date": "2026-12-08",
            "lost_time": "09:30",
            "location": "Engineering Block Lobby",
            "confidential_clues": "Miniature brass compass charm with letter K scratched on back",
            "image_urls": lost_imgs,
        },
    )
    assert lost_res.status_code == 201
    lost_id = lost_res.json()["report"]["lost_item_id"]
    # Confidential clues must NEVER be returned publicly
    assert "confidential_clues" not in lost_res.json()["report"]

    # 3. Finder submits matching Found Item
    up_f = client.post("/api/ai/uploads", headers=f_hdr, files={"files": ("found_keys.png", _make_png_bytes((22, 95, 205)), "image/png")})
    assert up_f.status_code == 200
    found_res = client.post(
        "/api/found-items",
        headers=f_hdr,
        json={
            "item_name": "Keys with Cyan Lanyard",
            "category": "Keys",
            "description": "Two brass keys on a cyan robotics lanyard found near lobby bench",
            "colour": "Cyan",
            "brand": "Yale",
            "distinguishing_features": "Cyan robotics lanyard, compass charm",
            "found_date": "2026-12-08",
            "found_time": "10:05",
            "location": "Engineering Block Lobby",
            "safe_handover_location": "Campus Security Desk (Main Gate)",
            "confidential_details": "Letter K scratched on back of miniature compass charm",
            "image_urls": up_f.json()["image_urls"],
        },
    )
    assert found_res.status_code == 201
    found_id = found_res.json()["report"]["found_item_id"]

    # 4. Investigation Center shows 7-step timeline & matches
    inv_res = client.get(f"/api/ai/investigations/{lost_id}", headers=s_hdr)
    assert inv_res.status_code == 200
    inv_data = inv_res.json()
    assert len(inv_data["investigation"]["timeline"]) == 7
    matched = [m for m in inv_data["matches"] if m["found_item_id"] == found_id]
    assert len(matched) == 1
    match_id = matched[0]["match_id"]
    assert matched[0]["overall_score"] >= 70.0

    # 5. Start & complete Ownership Verification
    ver_start = client.post(f"/api/verification/start/{match_id}", headers=s_hdr)
    assert ver_start.status_code == 200
    ver = ver_start.json()["verification"]
    assert "encrypted_or_protected_answers" not in ver

    answers = [
        {
            "question_id": q["question_id"],
            "answer": "Cyan robotics lanyard with miniature brass compass charm scratched letter K Engineering Block Lobby 09:30",
        }
        for q in ver["questions"]
    ]
    ver_sub = client.post(f"/api/verification/{ver['verification_id']}/submit", headers=s_hdr, json={"responses": answers})
    assert ver_sub.status_code == 200
    assert ver_sub.json()["verification"]["verification_status"] == "Verification Passed"

    # 6. Schedule handover & confirm from both parties
    sched = client.post(
        "/api/recovery/schedule",
        headers=s_hdr,
        json={
            "match_id": match_id,
            "handover_location": "Campus Security Desk (Main Gate)",
            "proposed_time": "2026-12-08 17:00",
        },
    )
    assert sched.status_code == 200
    rec_id = sched.json()["recovery"]["recovery_id"]

    c1 = client.post(f"/api/recovery/{rec_id}/confirm", headers=s_hdr, json={"confirmed": True})
    assert c1.json()["recovery"]["recovery_status"] == "HANDOVER SCHEDULED"

    c2 = client.post(f"/api/recovery/{rec_id}/confirm", headers=f_hdr, json={"confirmed": True})
    assert c2.json()["recovery"]["recovery_status"] == "RECOVERED"

    # 7. Admin analytics reflects the recovery & agent logs
    logs = client.get("/api/admin/agent-logs", headers=a_hdr)
    assert logs.status_code == 200
    assert logs.json()["total"] > 0
