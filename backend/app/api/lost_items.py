import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.agents.base import utc_now_iso
from app.agents.orchestrator import orchestrator
from app.api.deps import get_current_user, redact_lost_item, require_roles
from app.core.config import get_settings
from app.db.base import DataStore
from app.db.repository import get_store
from app.models.schemas import LostItemCreate, LostItemUpdate, RecoveryStatus, UserRole
from app.services.storage_service import StorageService

router = APIRouter(prefix="/lost-items", tags=["Lost Items"])
storage_service = StorageService()


def _load_image_bytes(image_urls: List[str]) -> List[bytes]:
    out: List[bytes] = []
    for url in image_urls[:5]:
        b = storage_service.resolve_local_bytes(url)
        if b:
            out.append(b)
    return out


@router.post("", status_code=status.HTTP_201_CREATED)
def create_lost_item(
    payload: LostItemCreate,
    user: dict = Depends(require_roles(UserRole.STUDENT, UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    settings = get_settings()
    if len(payload.image_urls) > settings.MAX_IMAGES_PER_REPORT:
        raise HTTPException(status_code=400, detail="Maximum 5 photographs allowed per report.")

    report_id = f"LST-{uuid.uuid4().hex[:8].upper()}"
    doc = {
        "lost_item_id": report_id,
        "user_id": user["user_id"],
        "item_name": payload.item_name.strip(),
        "category": payload.category.value,
        "description": payload.description.strip(),
        "brand": payload.brand.strip() or "Unknown",
        "colour": payload.colour.strip(),
        "distinguishing_features": payload.distinguishing_features.strip(),
        "image_urls": payload.image_urls[:5],
        "lost_date": payload.lost_date.strip(),
        "lost_time": payload.lost_time.strip(),
        "location": payload.location.strip(),
        "additional_info": payload.additional_info.strip(),
        "contact_preference": payload.contact_preference.strip(),
        "confidential_clues": payload.confidential_clues.strip(),
        "status": RecoveryStatus.REPORTED.value,
        "is_demo": False,
        "created_at": utc_now_iso(),
    }
    store.insert("lost_items", report_id, doc)

    # Trigger Multi-Agent Orchestrator
    inv = orchestrator.investigate_report(store, "lost", doc, _load_image_bytes(doc["image_urls"]))
    refreshed = store.get("lost_items", report_id) or doc
    return {
        "report": redact_lost_item(refreshed, user),
        "investigation": inv,
        "matches_discovered": len(inv.get("match_ids", [])),
    }


@router.get("")
def list_lost_items(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    location: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    mine_only: bool = Query(default=False),
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    items = store.list("lost_items", order_by="created_at", descending=True)
    if mine_only:
        items = [i for i in items if i.get("user_id") == user["user_id"]]
    if category and category != "All":
        items = [i for i in items if i.get("category") == category]
    if status_filter and status_filter != "All":
        items = [i for i in items if i.get("status") == status_filter]
    if location:
        loc_l = location.lower()
        items = [i for i in items if loc_l in str(i.get("location", "")).lower()]
    if date_from:
        items = [i for i in items if str(i.get("lost_date", "")) >= date_from]
    if search:
        q = search.lower()
        items = [
            i
            for i in items
            if q in str(i.get("item_name", "")).lower()
            or q in str(i.get("description", "")).lower()
            or q in str(i.get("distinguishing_features", "")).lower()
            or q in str(i.get("lost_item_id", "")).lower()
            or q in str(i.get("location", "")).lower()
        ]
    return {"items": [redact_lost_item(i, user) for i in items], "total": len(items)}


@router.get("/{lost_item_id}")
def get_lost_item(
    lost_item_id: str,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    doc = store.get("lost_items", lost_item_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Lost item report not found.")
    return {"report": redact_lost_item(doc, user)}


@router.patch("/{lost_item_id}")
def update_lost_item(
    lost_item_id: str,
    payload: LostItemUpdate,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    doc = store.get("lost_items", lost_item_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Lost item report not found.")
    if user["role"] != UserRole.ADMIN.value and doc["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="You can only update your own lost item reports.")

    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    updated = store.update("lost_items", lost_item_id, updates)
    return {"report": redact_lost_item(updated or doc, user)}


@router.post("/{lost_item_id}/close")
def close_lost_item(
    lost_item_id: str,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    doc = store.get("lost_items", lost_item_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Lost item report not found.")
    if user["role"] != UserRole.ADMIN.value and doc["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Only the owner or an administrator can close this report.")

    updated = store.update("lost_items", lost_item_id, {"status": "CLOSED"})
    return {"report": redact_lost_item(updated or doc, user)}
