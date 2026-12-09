import uuid
from fastapi import APIRouter, Depends, HTTPException

from app.agents.base import make_agent_log, utc_now_iso
from app.agents.notification_agent import NotificationAgent
from app.agents.ownership_verification import OwnershipVerificationAgent
from app.api.deps import get_current_user, redact_verification, require_roles
from app.core.rate_limit import limit_requests
from app.db.base import DataStore
from app.db.repository import get_store
from app.models.schemas import (
    AdminVerificationDecision,
    MatchStatus,
    NotificationType,
    RecoveryStatus,
    UserRole,
    VerificationStatus,
    VerificationSubmitRequest,
)

router = APIRouter(prefix="/verification", tags=["Ownership Verification"])
verification_agent = OwnershipVerificationAgent()
notification_agent = NotificationAgent()


@router.get("")
def list_verifications(
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    vers = store.list("verifications", order_by="created_at", descending=True)
    visible = []
    for v in vers:
        match = store.get("matches", v["match_id"])
        lost = store.get("lost_items", match["lost_item_id"]) if match else None
        found = store.get("found_items", match["found_item_id"]) if match else None
        if user["role"] != UserRole.ADMIN.value:
            is_owner = lost and lost.get("user_id") == user["user_id"]
            is_finder = found and found.get("finder_id") == user["user_id"]
            if not (is_owner or is_finder):
                continue
        safe = redact_verification(v)
        safe["item_name"] = lost["item_name"] if lost else "Unknown Item"
        safe["category"] = lost["category"] if lost else "Other"
        safe["match_score"] = match["overall_score"] if match else 0
        visible.append(safe)
    return {"verifications": visible}


@router.post("/start/{match_id}")
def start_verification(
    match_id: str,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    match = store.get("matches", match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")
    lost = store.get("lost_items", match["lost_item_id"])
    found = store.get("found_items", match["found_item_id"])
    if not lost or not found:
        raise HTTPException(status_code=404, detail="Associated lost/found report missing.")

    if user["role"] not in {UserRole.ADMIN.value, UserRole.STUDENT.value, UserRole.FINDER.value}:
        raise HTTPException(status_code=403, detail="Unauthorized.")
    if user["role"] == UserRole.STUDENT.value and lost["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Only the item owner or an administrator can initiate this claim.")

    existing = store.find_one("verifications", {"match_id": match_id})
    if existing:
        return {"verification": redact_verification(existing)}

    questions, encrypted_ans, high_risk = verification_agent.generate_questions(lost, found, match)
    ver_id = f"VER-{uuid.uuid4().hex[:8].upper()}"
    doc = {
        "verification_id": ver_id,
        "match_id": match_id,
        "lost_item_id": lost["lost_item_id"],
        "found_item_id": found["found_item_id"],
        "claimant_id": lost["user_id"],
        "questions": questions,
        "encrypted_or_protected_answers": encrypted_ans,
        "claimant_responses": [],
        "verification_score": 0.0,
        "verification_status": VerificationStatus.PENDING.value,
        "high_risk": high_risk,
        "flagged_reasons": [],
        "reviewed_by": None,
        "reviewer_notes": "",
        "created_at": utc_now_iso(),
    }
    store.insert("verifications", ver_id, doc)
    store.update("matches", match_id, {"status": MatchStatus.VERIFICATION_REQUESTED.value})
    store.update("lost_items", lost["lost_item_id"], {"status": RecoveryStatus.VERIFICATION_PENDING.value})
    store.update("found_items", found["found_item_id"], {"status": RecoveryStatus.VERIFICATION_PENDING.value})

    log_id = f"LOG-{uuid.uuid4().hex[:8].upper()}"
    store.insert(
        "agent_logs",
        log_id,
        make_agent_log(
            log_id,
            verification_agent.AGENT_NAME,
            match_id,
            "generate_verification_questions",
            {"verification_id": ver_id, "question_count": len(questions), "high_risk": high_risk},
        ),
    )

    notification_agent.notify(
        store,
        recipient_id=lost["user_id"],
        notification_type=NotificationType.VERIFICATION_REQUEST.value,
        message=f"Please answer {len(questions)} ownership verification questions for '{lost['item_name']}' ({ver_id}).",
        related_report_id=ver_id,
        dedupe_key=f"start-{ver_id}",
    )
    return {"verification": redact_verification(doc)}


@router.get("/{verification_id}")
def get_verification(
    verification_id: str,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    ver = store.get("verifications", verification_id)
    if not ver:
        raise HTTPException(status_code=404, detail="Verification session not found.")
    match = store.get("matches", ver["match_id"])
    lost = store.get("lost_items", match["lost_item_id"]) if match else None
    found = store.get("found_items", match["found_item_id"]) if match else None
    if user["role"] != UserRole.ADMIN.value:
        if (not lost or lost["user_id"] != user["user_id"]) and (not found or found["finder_id"] != user["user_id"]):
            raise HTTPException(status_code=403, detail="Access denied to this verification record.")
    return {"verification": redact_verification(ver)}


@router.post("/{verification_id}/submit", dependencies=[Depends(limit_requests("ver_submit", 20, 60))])
def submit_verification_answers(
    verification_id: str,
    payload: VerificationSubmitRequest,
    user: dict = Depends(require_roles(UserRole.STUDENT, UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    ver = store.get("verifications", verification_id)
    if not ver:
        raise HTTPException(status_code=404, detail="Verification session not found.")
    if user["role"] != UserRole.ADMIN.value and ver.get("claimant_id") != user["user_id"]:
        raise HTTPException(status_code=403, detail="Only the claimant can submit answers.")

    match = store.get("matches", ver["match_id"])
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")

    resp_dicts = [r.model_dump() for r in payload.responses]
    evaluation = verification_agent.evaluate_responses(ver, resp_dicts, match)

    updated = store.update(
        "verifications",
        verification_id,
        {
            "claimant_responses": resp_dicts,
            "verification_score": evaluation["verification_score"],
            "verification_status": evaluation["verification_status"],
            "flagged_reasons": evaluation["flagged_reasons"],
        },
    )

    if evaluation["verification_status"] == VerificationStatus.PASSED.value:
        store.update("matches", match["match_id"], {"status": MatchStatus.VERIFIED.value})
        store.update("lost_items", ver["lost_item_id"], {"status": RecoveryStatus.VERIFIED.value})
        store.update("found_items", ver["found_item_id"], {"status": RecoveryStatus.VERIFIED.value})

    log_id = f"LOG-{uuid.uuid4().hex[:8].upper()}"
    store.insert(
        "agent_logs",
        log_id,
        make_agent_log(
            log_id,
            verification_agent.AGENT_NAME,
            verification_id,
            "evaluate_claimant_responses",
            evaluation,
        ),
    )

    notification_agent.notify(
        store,
        recipient_id=ver["claimant_id"],
        notification_type=NotificationType.VERIFICATION_RESULT.value,
        message=f"Verification {verification_id} status updated to: {evaluation['verification_status']} (score {evaluation['verification_score']}%).",
        related_report_id=verification_id,
    )

    found = store.get("found_items", ver["found_item_id"])
    if found:
        notification_agent.notify(
            store,
            recipient_id=found["finder_id"],
            notification_type=NotificationType.VERIFICATION_RESULT.value,
            message=f"Claimant verification for '{found['item_name']}' is now '{evaluation['verification_status']}'.",
            related_report_id=ver["found_item_id"],
        )

    return {"verification": redact_verification(updated or ver)}


@router.post("/{verification_id}/admin-decision")
def admin_decide_verification(
    verification_id: str,
    payload: AdminVerificationDecision,
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    ver = store.get("verifications", verification_id)
    if not ver:
        raise HTTPException(status_code=404, detail="Verification record not found.")

    updated = store.update(
        "verifications",
        verification_id,
        {
            "verification_status": payload.decision.value,
            "reviewed_by": admin["user_id"],
            "reviewer_notes": payload.notes.strip(),
        },
    )

    if payload.decision == VerificationStatus.PASSED:
        store.update("matches", ver["match_id"], {"status": MatchStatus.VERIFIED.value})
        store.update("lost_items", ver["lost_item_id"], {"status": RecoveryStatus.VERIFIED.value})
        store.update("found_items", ver["found_item_id"], {"status": RecoveryStatus.VERIFIED.value})
    elif payload.decision == VerificationStatus.REJECTED:
        store.update("matches", ver["match_id"], {"status": MatchStatus.REJECTED.value})

    notification_agent.notify(
        store,
        recipient_id=ver["claimant_id"],
        notification_type=NotificationType.VERIFICATION_RESULT.value,
        message=f"Administrator reviewed verification {verification_id}: {payload.decision.value}.",
        related_report_id=verification_id,
    )
    return {"verification": redact_verification(updated or ver)}
