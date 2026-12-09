import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.agents.base import utc_now_iso
from app.agents.orchestrator import orchestrator
from app.api.deps import get_current_user, redact_found_item, require_roles
from app.core.config import get_settings
from app.db.base import DataStore
from app.db.repository import get_store
from app.models.schemas import FoundItemCreate, FoundItemUpdate, RecoveryStatus, UserRole
from app.services.storage_service import StorageService

router = APIRouter(prefix="/found-items", tags=["Found Items"])
storage_service = StorageService()


def _load_image_bytes(image_urls: List[str]) -> List[bytes]:
    out: List[bytes] = []
    for url in image_urls[:5]:
        b = storage_service.resolve_local_bytes(url)
        if b:
            out.append(b)
    return out


@router.post("", status_code=status.HTTP_201_CREATED)
def create_found_item(
    payload: FoundItemCreate,
    user: dict = Depends(require_roles(UserRole.FINDER, UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    settings = get_settings()
    if len(payload.image_urls) > settings.MAX_IMAGES_PER_REPORT:
        raise HTTPException(status_code=400, detail="Maximum 5 photographs allowed per report.")

    report_id = f"FND-{uuid.uuid4().hex[:8].upper()}"
    doc = {
        "found_item_id": report_id,
        "finder_id": user["user_id"],
        "item_name": payload.item_name.strip(),
        "category": payload.category.value,
        "description": payload.description.strip(),
        "colour": payload.colour.strip(),
        "brand": payload.brand.strip() or "Not Visible",
        "distinguishing_features": payload.distinguishing_features.strip(),
        "image_urls": payload.image_urls[:5],
        "found_date": payload.found_date.strip(),
        "found_time": payload.found_time.strip(),
        "location": payload.location.strip(),
        "safe_handover_location": payload.safe_handover_location.strip(),
        "additional_notes": payload.additional_notes.strip(),
        "confidential_details": payload.confidential_details.strip(),
        "status": RecoveryStatus.REPORTED.value,
        "is_demo": False,
        "created_at": utc_now_iso(),
    }
    store.insert("found_items", report_id, doc)

    inv = orchestrator.investigate_report(store, "found", doc, _load_image_bytes(doc["image_urls"]))
    refreshed = store.get("found_items", report_id) or doc
    return {
        "report": redact_found_item(refreshed, user),
        "investigation": inv,
        "matches_discovered": len(inv.get("match_ids", [])),
    }


@router.get("")
def list_found_items(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    location: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    mine_only: bool = Query(default=False),
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    items = store.list("found_items", order_by="created_at", descending=True)
    if mine_only:
        items = [i for i in items if i.get("finder_id") == user["user_id"]]
    if category and category != "All":
        items = [i for i in items if i.get("category") == category]
    if status_filter and status_filter != "All":
        items = [i for i in items if i.get("status") == status_filter]
    if location:
        loc_l = location.lower()
        items = [i for i in items if loc_l in str(i.get("location", "")).lower()]
    if date_from:
        items = [i for i in items if str(i.get("found_date", "")) >= date_from]
    if search:
        q = search.lower()
        items = [
            i
            for i in items
            if q in str(i.get("item_name", "")).lower()
            or q in str(i.get("description", "")).lower()
            or q in str(i.get("distinguishing_features", "")).lower()
            or q in str(i.get("found_item_id", "")).lower()
            or q in str(i.get("location", "")).lower()
        ]
    return {"items": [redact_found_item(i, user) for i in items], "total": len(items)}


@router.get("/{found_item_id}")
def get_found_item(
    found_item_id: str,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    doc = store.get("found_items", found_item_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Found item report not found.")
    return {"report": redact_found_item(doc, user)}


@router.patch("/{found_item_id}")
def update_found_item(
    found_item_id: str,
    payload: FoundItemUpdate,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    doc = store.get("found_items", found_item_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Found item report not found.")
    if user["role"] != UserRole.ADMIN.value and doc["finder_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="You can only update your own found item reports.")

    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    updated = store.update("found_items", found_item_id, updates)
    return {"report": redact_found_item(updated or doc, user)}
