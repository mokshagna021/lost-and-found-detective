from typing import List
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.agents.orchestrator import orchestrator
from app.api.deps import get_current_user, redact_found_item, redact_lost_item
from app.core.config import get_settings
from app.core.rate_limit import limit_requests
from app.db.base import DataStore
from app.db.repository import get_store
from app.models.schemas import UserRole
from app.services.gemini_client import gemini_client
from app.services.storage_service import StorageService

router = APIRouter(prefix="/ai", tags=["AI Investigation"])
storage_service = StorageService()


@router.get("/status")
def ai_engine_status():
    settings = get_settings()
    return {
        "ai_mode": "gemini" if gemini_client.is_configured else "demo_heuristic",
        "gemini_model": settings.GEMINI_MODEL,
        "embedding_model": settings.GEMINI_EMBEDDING_MODEL,
        "matching_weights": settings.matching_weights,
        "database_backend": settings.DATABASE_BACKEND,
    }


@router.post("/uploads", dependencies=[Depends(limit_requests("image_upload", 30, 60))])
async def upload_images(
    files: List[UploadFile] = File(...),
    user: dict = Depends(get_current_user),
):
    settings = get_settings()
    if len(files) > settings.MAX_IMAGES_PER_REPORT:
        raise HTTPException(status_code=400, detail="Maximum 5 photographs can be uploaded per request.")
    urls: List[str] = []
    for f in files:
        url, _ = await storage_service.save_image(f, user["user_id"])
        urls.append(url)
    return {"image_urls": urls}


@router.post("/analyze-preview", dependencies=[Depends(limit_requests("ai_preview", 20, 60))])
async def analyze_image_preview(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    """Run Vision Detective Agent on a single uploaded image before final form submission."""
    url, img_bytes = await storage_service.save_image(file, user["user_id"])
    vision_result = orchestrator.vision_agent.analyze(
        {"item_name": "Uploaded Item", "category": "Other", "colour": "", "brand": "Not Visible"},
        [img_bytes],
    )
    return {"image_url": url, "vision": vision_result}


@router.get("/investigations")
def list_investigations(
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    invs = store.list("investigations", order_by="updated_at", descending=True)
    result = []
    for inv in invs:
        rid = inv["report_id"]
        rtype = inv["report_type"]
        report = store.get("lost_items" if rtype == "lost" else "found_items", rid)
        if not report:
            continue
        safe_report = redact_lost_item(report, user) if rtype == "lost" else redact_found_item(report, user)
        result.append({**inv, "report": safe_report})
    return {"investigations": result}


@router.get("/investigations/{report_id}")
def get_investigation(
    report_id: str,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    inv = store.get("investigations", report_id)
    lost = store.get("lost_items", report_id)
    found = store.get("found_items", report_id)
    report = lost or found
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    rtype = "lost" if lost else "found"
    if not inv:
        imgs = [b for u in report.get("image_urls", []) if (b := storage_service.resolve_local_bytes(u))]
        inv = orchestrator.investigate_report(store, rtype, report, imgs)

    # Fetch candidate matches associated with this report
    filter_key = "lost_item_id" if rtype == "lost" else "found_item_id"
    matches = store.list("matches", filters={filter_key: report_id}, order_by="overall_score", descending=True)
    enriched_matches = []
    for m in matches:
        other_id = m["found_item_id"] if rtype == "lost" else m["lost_item_id"]
        other_doc = store.get("found_items" if rtype == "lost" else "lost_items", other_id)
        safe_other = (
            redact_found_item(other_doc, user)
            if (rtype == "lost" and other_doc)
            else redact_lost_item(other_doc, user)
            if other_doc
            else None
        )
        enriched_matches.append({**m, "candidate_report": safe_other})

    safe_report = redact_lost_item(report, user) if rtype == "lost" else redact_found_item(report, user)
    return {"investigation": inv, "report": safe_report, "matches": enriched_matches}


@router.post("/investigations/{report_id}/run", dependencies=[Depends(limit_requests("ai_run", 20, 60))])
def run_investigation(
    report_id: str,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    lost = store.get("lost_items", report_id)
    found = store.get("found_items", report_id)
    report = lost or found
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    owner_id = report.get("user_id") if lost else report.get("finder_id")
    if user["role"] != UserRole.ADMIN.value and owner_id != user["user_id"]:
        raise HTTPException(status_code=403, detail="Only the report owner or an admin can re-run investigation.")

    rtype = "lost" if lost else "found"
    imgs = [b for u in report.get("image_urls", []) if (b := storage_service.resolve_local_bytes(u))]
    inv = orchestrator.investigate_report(store, rtype, report, imgs)
    return {"investigation": inv, "matches_discovered": len(inv.get("match_ids", []))}


@router.get("/public-showcase")
def public_landing_showcase(store: DataStore = Depends(get_store)):
    """Public non-sensitive aggregate stats & clearly labelled sample demo case for Landing Page."""
    lost = store.list("lost_items")
    found = store.list("found_items")
    matches = store.list("matches")
    recoveries = store.list("recoveries")
    recovered_count = sum(1 for r in recoveries if r.get("recovery_status") == "RECOVERED")

    # Provide sample match demonstration safely (non-PII)
    sample_match = None
    if matches:
        top = sorted(matches, key=lambda m: m.get("overall_score", 0), reverse=True)[0]
        l_doc = store.get("lost_items", top["lost_item_id"])
        f_doc = store.get("found_items", top["found_item_id"])
        if l_doc and f_doc:
            sample_match = {
                "match_id": top["match_id"],
                "lost_title": l_doc["item_name"],
                "found_title": f_doc["item_name"],
                "category": l_doc["category"],
                "overall_score": top["overall_score"],
                "confidence_band": top["confidence_band"],
                "visual_similarity": top["visual_similarity"],
                "description_similarity": top["description_similarity"],
                "distinguishing_feature_score": top["distinguishing_feature_score"],
                "location_score": top["location_score"],
                "time_score": top["time_score"],
                "reasoning": top["reasoning"][:3],
                "is_sample_demo": bool(l_doc.get("is_demo")),
            }

    return {
        "stats": {
            "items_reported": len(lost) + len(found),
            "matches_discovered": len(matches),
            "belongings_recovered": recovered_count,
            "ai_mode": "gemini" if gemini_client.is_configured else "demo_heuristic",
        },
        "sample_match": sample_match,
    }
