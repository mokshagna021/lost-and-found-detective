from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_current_user
from app.db.base import DataStore
from app.db.repository import get_store

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(
    category: Optional[str] = Query(default=None),
    unread_only: bool = Query(default=False),
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    items = store.list(
        "notifications",
        filters={"recipient_id": user["user_id"]},
        order_by="created_at",
        descending=True,
    )
    if category and category != "All":
        items = [i for i in items if i.get("notification_type") == category]
    if unread_only:
        items = [i for i in items if not i.get("read_status")]
    unread_count = sum(
        1
        for i in store.list("notifications", filters={"recipient_id": user["user_id"]})
        if not i.get("read_status")
    )
    return {"notifications": items, "unread_count": unread_count}


@router.post("/{notification_id}/read")
def mark_read(
    notification_id: str,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    ntf = store.get("notifications", notification_id)
    if not ntf:
        raise HTTPException(status_code=404, detail="Notification not found.")
    if ntf["recipient_id"] != user["user_id"] and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Unauthorized.")
    updated = store.update("notifications", notification_id, {"read_status": True})
    return {"notification": updated or ntf}


@router.post("/read-all")
def mark_all_read(
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    items = store.list("notifications", filters={"recipient_id": user["user_id"]})
    for i in items:
        if not i.get("read_status"):
            store.update("notifications", i["notification_id"], {"read_status": True})
    return {"marked_read": len(items)}
