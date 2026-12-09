import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.agents.base import utc_now_iso
from app.agents.notification_agent import NotificationAgent
from app.api.deps import get_current_user, redact_found_item, redact_lost_item
from app.db.base import DataStore
from app.db.repository import get_store
from app.models.schemas import MatchActionRequest, MatchStatus, NotificationType, UserRole

router = APIRouter(prefix="/matches", tags=["Smart Matches"])
notification_agent = NotificationAgent()


def _enrich_match(m: dict, viewer: dict, store: DataStore) -> dict:
    lost = store.get("lost_items", m["lost_item_id"])
    found = store.get("found_items", m["found_item_id"])
    ver = store.find_one("verifications", {"match_id": m["match_id"]})
    rec = store.find_one("recoveries", {"match_id": m["match_id"]})
    return {
        **m,
        "lost_item": redact_lost_item(lost, viewer) if lost else None,
        "found_item": redact_found_item(found, viewer) if found else None,
        "verification_id": ver["verification_id"] if ver else None,
        "verification_status": ver["verification_status"] if ver else None,
        "recovery_id": rec["recovery_id"] if rec else None,
        "recovery_status": rec["recovery_status"] if rec else None,
    }


@router.get("")
def list_matches(
    confidence_band: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    mine_only: bool = Query(default=False),
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    matches = store.list("matches", order_by="overall_score", descending=True)
    enriched = []
    for m in matches:
        lost = store.get("lost_items", m["lost_item_id"])
        found = store.get("found_items", m["found_item_id"])
        if mine_only and user["role"] != UserRole.ADMIN.value:
            is_mine = (lost and lost.get("user_id") == user["user_id"]) or (
                found and found.get("finder_id") == user["user_id"]
            )
            if not is_mine:
                continue
        if confidence_band and confidence_band != "All":
            score = float(m.get("overall_score", 0))
            if confidence_band == "High" and score < 80:
                continue
            if confidence_band == "Medium" and not (50 <= score < 80):
                continue
            if confidence_band == "Low" and score >= 50:
                continue
        if status_filter and status_filter != "All" and m.get("status") != status_filter:
            continue
        if category and category != "All":
            if (not lost or lost.get("category") != category) and (not found or found.get("category") != category):
                continue
        if search:
            q = search.lower()
            blob = " ".join(
                [
                    m.get("match_id", ""),
                    lost.get("item_name", "") if lost else "",
                    found.get("item_name", "") if found else "",
                    lost.get("location", "") if lost else "",
                    found.get("location", "") if found else "",
                ]
            ).lower()
            if q not in blob:
                continue
        enriched.append(_enrich_match(m, user, store))
    return {"matches": enriched, "total": len(enriched)}


@router.get("/{match_id}")
def get_match(
    match_id: str,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    m = store.get("matches", match_id)
    if not m:
        raise HTTPException(status_code=404, detail="Match not found.")
    return {"match": _enrich_match(m, user, store)}


@router.post("/{match_id}/action")
def act_on_match(
    match_id: str,
    payload: MatchActionRequest,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    m = store.get("matches", match_id)
    if not m:
        raise HTTPException(status_code=404, detail="Match not found.")

    lost = store.get("lost_items", m["lost_item_id"])
    found = store.get("found_items", m["found_item_id"])
    is_participant = (
        user["role"] == UserRole.ADMIN.value
        or (lost and lost.get("user_id") == user["user_id"])
        or (found and found.get("finder_id") == user["user_id"])
    )
    if not is_participant and payload.action != "report_suspicious":
        raise HTTPException(status_code=403, detail="Only involved parties or administrators can modify this match.")

    if payload.action == "save":
        updated = store.update("matches", match_id, {"status": MatchStatus.SAVED.value})
    elif payload.action == "reject":
        updated = store.update("matches", match_id, {"status": MatchStatus.REJECTED.value})
    elif payload.action == "request_verification":
        updated = store.update("matches", match_id, {"status": MatchStatus.VERIFICATION_REQUESTED.value})
        if lost:
            notification_agent.notify(
                store,
                recipient_id=lost["user_id"],
                notification_type=NotificationType.VERIFICATION_REQUEST.value,
                message=f"Ownership verification requested for match {match_id} ({lost['item_name']}).",
                related_report_id=match_id,
                dedupe_key=f"ver-req-{match_id}",
            )
    else:  # report_suspicious
        updated = store.update("matches", match_id, {"status": MatchStatus.SUSPICIOUS.value})
        flag_id = f"FLG-{uuid.uuid4().hex[:8].upper()}"
        store.insert(
            "flagged_content",
            flag_id,
            {
                "flag_id": flag_id,
                "report_type": "match",
                "report_id": match_id,
                "reported_by": user["user_id"],
                "reason": payload.reason or "Suspicious match flagged by user.",
                "status": "open",
                "created_at": utc_now_iso(),
            },
        )
    return {"match": _enrich_match(updated or m, user, store)}
