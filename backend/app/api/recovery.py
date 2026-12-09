import uuid
from fastapi import APIRouter, Depends, HTTPException

from app.agents.base import make_agent_log
from app.agents.notification_agent import NotificationAgent
from app.agents.recovery_coordination import RecoveryCoordinationAgent
from app.api.deps import get_current_user, redact_found_item, redact_lost_item, require_roles
from app.db.base import DataStore
from app.db.repository import get_store
from app.models.schemas import (
    DisputeCreateRequest,
    DisputeResolveRequest,
    HandoverConfirmRequest,
    HandoverScheduleRequest,
    NotificationType,
    RecoveryStatus,
    UserRole,
    VerificationStatus,
)

router = APIRouter(prefix="/recovery", tags=["Recovery Tracking"])
recovery_agent = RecoveryCoordinationAgent()
notification_agent = NotificationAgent()


def _enrich_recovery(rec: dict, viewer: dict, store: DataStore) -> dict:
    lost = store.get("lost_items", rec["lost_item_id"])
    found = store.get("found_items", rec["found_item_id"])
    match = store.get("matches", rec["match_id"])
    ver = store.find_one("verifications", {"match_id": rec["match_id"]})
    return {
        **rec,
        "lost_item": redact_lost_item(lost, viewer) if lost else None,
        "found_item": redact_found_item(found, viewer) if found else None,
        "match_score": match.get("overall_score") if match else None,
        "verification_status": ver.get("verification_status") if ver else None,
        "suggested_locations": recovery_agent.suggest_locations(
            lost.get("location", "") if lost else "",
            found.get("location", "") if found else "",
        ),
    }


@router.get("")
def list_recoveries(
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    recs = store.list("recoveries", order_by="created_at", descending=True)
    visible = []
    for r in recs:
        lost = store.get("lost_items", r["lost_item_id"])
        found = store.get("found_items", r["found_item_id"])
        if user["role"] != UserRole.ADMIN.value:
            is_owner = lost and lost.get("user_id") == user["user_id"]
            is_finder = found and found.get("finder_id") == user["user_id"]
            if not (is_owner or is_finder):
                continue
        visible.append(_enrich_recovery(r, user, store))

    # Also return active dashboard-level pipeline items (lost/found reports that have not reached recovery record yet)
    lost_all = store.list("lost_items", order_by="created_at", descending=True)
    if user["role"] == UserRole.STUDENT.value:
        lost_all = [l for l in lost_all if l.get("user_id") == user["user_id"]]
    elif user["role"] == UserRole.FINDER.value:
        lost_all = []

    found_all = store.list("found_items", order_by="created_at", descending=True)
    if user["role"] == UserRole.FINDER.value:
        found_all = [f for f in found_all if f.get("finder_id") == user["user_id"]]
    elif user["role"] == UserRole.STUDENT.value:
        found_all = []

    return {
        "recoveries": visible,
        "tracked_lost": [redact_lost_item(l, user) for l in lost_all],
        "tracked_found": [redact_found_item(f, user) for f in found_all],
        "suggested_locations": recovery_agent.suggest_locations("", ""),
    }


@router.post("/schedule")
def schedule_handover(
    payload: HandoverScheduleRequest,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    match = store.get("matches", payload.match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    lost = store.get("lost_items", match["lost_item_id"])
    found = store.get("found_items", match["found_item_id"])
    if not lost or not found:
        raise HTTPException(status_code=404, detail="Related items not found.")

    if user["role"] != UserRole.ADMIN.value and user["user_id"] not in {lost["user_id"], found["finder_id"]}:
        raise HTTPException(status_code=403, detail="Unauthorized to schedule handover for this match.")

    ver = store.find_one("verifications", {"match_id": payload.match_id})
    if not ver or ver.get("verification_status") != VerificationStatus.PASSED.value:
        raise HTTPException(
            status_code=400,
            detail="Handover can only be scheduled after Ownership Verification is Passed (or approved by Admin).",
        )

    rec = recovery_agent.schedule_handover(
        store, match, payload.handover_location.strip(), payload.proposed_time.strip(), payload.notes.strip()
    )

    log_id = f"LOG-{uuid.uuid4().hex[:8].upper()}"
    store.insert(
        "agent_logs",
        log_id,
        make_agent_log(
            log_id,
            recovery_agent.AGENT_NAME,
            rec["recovery_id"],
            "schedule_handover",
            {"location": payload.handover_location, "proposed_time": payload.proposed_time},
        ),
    )

    notification_agent.notify(
        store,
        recipient_id=lost["user_id"],
        notification_type=NotificationType.HANDOVER_SCHEDULED.value,
        message=f"Handover scheduled at {payload.handover_location} ({payload.proposed_time}) for '{lost['item_name']}'.",
        related_report_id=rec["recovery_id"],
    )
    notification_agent.notify(
        store,
        recipient_id=found["finder_id"],
        notification_type=NotificationType.HANDOVER_SCHEDULED.value,
        message=f"Handover scheduled at {payload.handover_location} ({payload.proposed_time}) for '{found['item_name']}'.",
        related_report_id=rec["recovery_id"],
    )

    return {"recovery": _enrich_recovery(rec, user, store)}


@router.post("/{recovery_id}/confirm")
def confirm_handover(
    recovery_id: str,
    payload: HandoverConfirmRequest,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    rec = store.get("recoveries", recovery_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found.")
    lost = store.get("lost_items", rec["lost_item_id"])
    found = store.get("found_items", rec["found_item_id"])

    if user["role"] != UserRole.ADMIN.value:
        if (not lost or lost["user_id"] != user["user_id"]) and (not found or found["finder_id"] != user["user_id"]):
            raise HTTPException(status_code=403, detail="Unauthorized to confirm this handover.")

    actor_role = user["role"]
    if lost and lost["user_id"] == user["user_id"] and user["role"] != UserRole.ADMIN.value:
        actor_role = "student"
    elif found and found["finder_id"] == user["user_id"] and user["role"] != UserRole.ADMIN.value:
        actor_role = "finder"

    updated = recovery_agent.confirm_handover(store, rec, actor_role, payload.confirmed)

    if updated.get("recovery_status") == RecoveryStatus.RECOVERED.value:
        if lost:
            notification_agent.notify(
                store,
                recipient_id=lost["user_id"],
                notification_type=NotificationType.ITEM_RECOVERED.value,
                message=f"'{lost['item_name']}' is confirmed RECOVERED! Case closed.",
                related_report_id=recovery_id,
                dedupe_key=f"recovered-{recovery_id}",
            )
        if found:
            notification_agent.notify(
                store,
                recipient_id=found["finder_id"],
                notification_type=NotificationType.ITEM_RECOVERED.value,
                message=f"Thank you! '{found['item_name']}' handover is confirmed RECOVERED.",
                related_report_id=recovery_id,
                dedupe_key=f"recovered-{recovery_id}",
            )
    elif found and actor_role == "student":
        notification_agent.notify(
            store,
            recipient_id=found["finder_id"],
            notification_type=NotificationType.FINDER_RESPONSE.value,
            message=f"Owner confirmed receipt for '{found['item_name']}'. Please confirm handover completion.",
            related_report_id=recovery_id,
        )

    return {"recovery": _enrich_recovery(updated, user, store)}


@router.post("/{recovery_id}/dispute")
def raise_dispute(
    recovery_id: str,
    payload: DisputeCreateRequest,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    rec = store.get("recoveries", recovery_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found.")
    updated = store.update(
        "recoveries",
        recovery_id,
        {"recovery_status": RecoveryStatus.DISPUTED.value, "dispute_reason": payload.reason.strip()},
    )
    store.update("lost_items", rec["lost_item_id"], {"status": RecoveryStatus.DISPUTED.value})
    store.update("found_items", rec["found_item_id"], {"status": RecoveryStatus.DISPUTED.value})
    return {"recovery": _enrich_recovery(updated or rec, user, store)}


@router.post("/{recovery_id}/resolve")
def resolve_dispute(
    recovery_id: str,
    payload: DisputeResolveRequest,
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    rec = store.get("recoveries", recovery_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found.")
    updated = store.update(
        "recoveries",
        recovery_id,
        {
            "recovery_status": payload.new_recovery_status.value,
            "resolution_notes": payload.resolution.strip(),
            "resolved_by": admin["user_id"],
        },
    )
    store.update("lost_items", rec["lost_item_id"], {"status": payload.new_recovery_status.value})
    store.update("found_items", rec["found_item_id"], {"status": payload.new_recovery_status.value})
    return {"recovery": _enrich_recovery(updated or rec, admin, store)}
