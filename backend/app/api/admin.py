from collections import Counter
import csv
from datetime import datetime
import io
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse

from app.agents.base import utc_now_iso
from app.agents.orchestrator import orchestrator
from app.api.deps import get_current_user, redact_found_item, redact_lost_item, redact_user, redact_verification, require_roles
from app.core.config import get_settings
from app.db.base import DataStore
from app.db.repository import get_store
from app.models.schemas import (
    AdminModerationRequest,
    MatchingWeightsUpdate,
    RecoveryStatus,
    ReportContentFlagRequest,
    UserRole,
    UserStatusUpdate,
)
from app.services.gemini_client import gemini_client

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/dashboard-summary")
def dashboard_summary(
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    """Shared dashboard overview scoped safely for Student, Finder, or Admin."""
    lost = store.list("lost_items", order_by="created_at", descending=True)
    found = store.list("found_items", order_by="created_at", descending=True)
    matches = store.list("matches", order_by="overall_score", descending=True)
    vers = store.list("verifications")
    recs = store.list("recoveries")
    ntfs = store.list("notifications", filters={"recipient_id": user["user_id"]}, order_by="created_at", descending=True)

    recovered_count = sum(1 for r in recs if r.get("recovery_status") == RecoveryStatus.RECOVERED.value)
    pending_ver = sum(1 for v in vers if v.get("verification_status") in {"Verification Pending", "Manual Review Required", "Additional Information Required"})
    total_lost = len(lost)
    success_rate = round((recovered_count / total_lost) * 100.0, 1) if total_lost else 0.0

    cat_counts = Counter(i.get("category", "Other") for i in lost + found)
    category_distribution = [{"category": k, "count": v} for k, v in cat_counts.most_common()]

    # Activity chart grouped by date (or demo labels cleanly noted)
    day_buckets = {}
    for item in lost:
        d = str(item.get("lost_date") or item.get("created_at", "")[:10])
        day_buckets.setdefault(d, {"date": d, "lost": 0, "found": 0, "recovered": 0})
        day_buckets[d]["lost"] += 1
    for item in found:
        d = str(item.get("found_date") or item.get("created_at", "")[:10])
        day_buckets.setdefault(d, {"date": d, "lost": 0, "found": 0, "recovered": 0})
        day_buckets[d]["found"] += 1
    for r in recs:
        if r.get("recovery_status") == RecoveryStatus.RECOVERED.value:
            d = str((r.get("completed_at") or r.get("created_at", ""))[:10])
            day_buckets.setdefault(d, {"date": d, "lost": 0, "found": 0, "recovered": 0})
            day_buckets[d]["recovered"] += 1

    activity_series = sorted(day_buckets.values(), key=lambda x: x["date"])[-10:]

    high_conf_matches = []
    for m in matches[:6]:
        l_doc = store.get("lost_items", m["lost_item_id"])
        f_doc = store.get("found_items", m["found_item_id"])
        high_conf_matches.append(
            {
                **m,
                "lost_item_name": l_doc.get("item_name") if l_doc else m["lost_item_id"],
                "found_item_name": f_doc.get("item_name") if f_doc else m["found_item_id"],
                "category": l_doc.get("category") if l_doc else "Other",
            }
        )

    demo_count = sum(1 for i in lost + found if i.get("is_demo"))
    live_count = len(lost) + len(found) - demo_count

    return {
        "kpis": {
            "total_lost": total_lost,
            "total_found": len(found),
            "potential_matches": len(matches),
            "recovered_items": recovered_count,
            "pending_verification": pending_ver,
            "recovery_success_rate": success_rate,
        },
        "data_provenance": {
            "demo_records": demo_count,
            "live_records": live_count,
            "ai_mode": "gemini" if gemini_client.is_configured else "demo_heuristic",
        },
        "recent_lost": [redact_lost_item(i, user) for i in lost[:5]],
        "recent_found": [redact_found_item(i, user) for i in found[:5]],
        "high_confidence_matches": high_conf_matches,
        "recent_notifications": ntfs[:5],
        "recovery_activity": activity_series,
        "category_distribution": category_distribution,
    }


@router.get("/analytics")
def admin_analytics(
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    lost = store.list("lost_items")
    found = store.list("found_items")
    matches = store.list("matches")
    recs = store.list("recoveries")
    logs = store.list("agent_logs")

    recovered = [r for r in recs if r.get("recovery_status") == RecoveryStatus.RECOVERED.value]
    total_reports = len(lost) + len(found)
    matched_lost_ids = {m["lost_item_id"] for m in matches if float(m.get("overall_score", 0)) >= 50}
    matching_rate = round((len(matched_lost_ids) / len(lost)) * 100.0, 1) if lost else 0.0
    recovery_rate = round((len(recovered) / len(lost)) * 100.0, 1) if lost else 0.0

    # Average time to recovery (hours)
    durations = []
    for r in recovered:
        try:
            start = datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
            end = datetime.fromisoformat(r["completed_at"].replace("Z", "+00:00"))
            durations.append(max(0.5, (end - start).total_seconds() / 3600.0))
        except Exception:
            continue
    avg_hours = round(sum(durations) / len(durations), 1) if durations else 0.0

    top_categories = [{"category": k, "count": v} for k, v in Counter(i.get("category", "Other") for i in lost + found).most_common()]
    hot_locations = [{"location": k, "count": v} for k, v in Counter(i.get("location", "Unknown") for i in lost + found).most_common(8)]
    agent_stats = [{"agent": k, "runs": v} for k, v in Counter(l.get("agent_name", "Unknown") for l in logs).most_common()]

    monthly = {}
    for item in lost:
        m = str(item.get("lost_date") or item.get("created_at", ""))[:7]
        monthly.setdefault(m, {"month": m, "reported": 0, "matched": 0, "recovered": 0})
        monthly[m]["reported"] += 1
    for m_doc in matches:
        mo = str(m_doc.get("created_at", ""))[:7]
        monthly.setdefault(mo, {"month": mo, "reported": 0, "matched": 0, "recovered": 0})
        monthly[mo]["matched"] += 1
    for r_doc in recovered:
        mo = str((r_doc.get("completed_at") or r_doc.get("created_at", "")))[:7]
        monthly.setdefault(mo, {"month": mo, "reported": 0, "matched": 0, "recovered": 0})
        monthly[mo]["recovered"] += 1

    demo_count = sum(1 for i in lost + found if i.get("is_demo"))
    return {
        "metrics": {
            "total_reports": total_reports,
            "lost_to_found_matching_rate": matching_rate,
            "successful_recovery_rate": recovery_rate,
            "avg_recovery_hours": avg_hours,
            "demo_records": demo_count,
            "live_records": total_reports - demo_count,
        },
        "top_categories": top_categories,
        "hot_locations": hot_locations,
        "monthly_trends": sorted(monthly.values(), key=lambda x: x["month"]),
        "agent_stats": agent_stats,
        "system_health": {
            "api_status": "healthy",
            "database_backend": get_settings().DATABASE_BACKEND,
            "ai_mode": "gemini" if gemini_client.is_configured else "demo_heuristic",
            "total_agent_runs": len(logs),
        },
    }


@router.get("/users")
def list_users(
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    users = store.list("users", order_by="created_at", descending=True)
    return {"users": [redact_user(u) for u in users]}


@router.patch("/users/{user_id}")
def update_user_status(
    user_id: str,
    payload: UserStatusUpdate,
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    target = store.get("users", user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    updates = {"account_status": payload.account_status.value}
    if payload.role is not None:
        updates["role"] = payload.role.value
    updated = store.update("users", user_id, updates)
    return {"user": redact_user(updated or target)}


@router.get("/agent-logs")
def list_agent_logs(
    agent_name: Optional[str] = Query(default=None),
    report_id: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    logs = store.list("agent_logs", order_by="timestamp", descending=True)
    if agent_name and agent_name != "All":
        logs = [l for l in logs if l.get("agent_name") == agent_name]
    if report_id:
        q = report_id.lower()
        logs = [l for l in logs if q in str(l.get("report_id", "")).lower()]
    total = len(logs)
    start = (page - 1) * page_size
    return {"logs": logs[start : start + page_size], "total": total, "page": page, "page_size": page_size}


@router.get("/duplicates")
def list_duplicate_candidates(
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    invs = store.list("investigations")
    findings = []
    for inv in invs:
        for dup in inv.get("duplicate_candidates", []):
            findings.append(
                {
                    "report_id": inv["report_id"],
                    "report_type": inv["report_type"],
                    **dup,
                }
            )
    return {"duplicates": findings}


@router.post("/flags")
def flag_inappropriate_content(
    payload: ReportContentFlagRequest,
    user: dict = Depends(get_current_user),
    store: DataStore = Depends(get_store),
):
    flag_id = f"FLG-{uuid.uuid4().hex[:8].upper()}"
    doc = {
        "flag_id": flag_id,
        "report_type": payload.report_type,
        "report_id": payload.report_id,
        "reported_by": user["user_id"],
        "reason": payload.reason.strip(),
        "status": "open",
        "created_at": utc_now_iso(),
    }
    store.insert("flagged_content", flag_id, doc)
    return {"flag": doc}


@router.get("/flags")
def list_flags(
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    return {"flags": store.list("flagged_content", order_by="created_at", descending=True)}


@router.post("/flags/{flag_id}/moderate")
def moderate_flag(
    flag_id: str,
    payload: AdminModerationRequest,
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    flg = store.get("flagged_content", flag_id)
    if not flg:
        raise HTTPException(status_code=404, detail="Flag not found.")
    updated = store.update(
        "flagged_content",
        flag_id,
        {"status": f"resolved:{payload.action}", "reviewed_by": admin["user_id"], "notes": payload.notes},
    )
    if payload.action == "close_report":
        col = "lost_items" if flg["report_type"] == "lost" else "found_items" if flg["report_type"] == "found" else "matches"
        store.update(col, flg["report_id"], {"status": "CLOSED"})
    return {"flag": updated or flg}


@router.get("/export")
def export_platform_report(
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    return {
        "exported_at": utc_now_iso(),
        "lost_items": [redact_lost_item(i, admin) for i in store.list("lost_items")],
        "found_items": [redact_found_item(i, admin) for i in store.list("found_items")],
        "matches": store.list("matches"),
        "verifications": [redact_verification(v) for v in store.list("verifications")],
        "recoveries": store.list("recoveries"),
    }


@router.get("/export-csv", response_class=PlainTextResponse)
def export_platform_csv(
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
    store: DataStore = Depends(get_store),
):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["type", "report_id", "item_name", "category", "colour", "location", "date", "status", "is_demo"])
    for l in store.list("lost_items"):
        writer.writerow(["lost", l["lost_item_id"], l["item_name"], l["category"], l["colour"], l["location"], l["lost_date"], l["status"], l.get("is_demo", False)])
    for f in store.list("found_items"):
        writer.writerow(["found", f["found_item_id"], f["item_name"], f["category"], f["colour"], f["location"], f["found_date"], f["status"], f.get("is_demo", False)])
    return PlainTextResponse(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=lost-found-detective-report.csv"},
    )


@router.get("/matching-weights")
def get_matching_weights(admin: dict = Depends(require_roles(UserRole.ADMIN))):
    return {"weights": orchestrator.matching_agent.get_weights()}


@router.put("/matching-weights")
def update_matching_weights(
    payload: MatchingWeightsUpdate,
    admin: dict = Depends(require_roles(UserRole.ADMIN)),
):
    raw = payload.model_dump()
    if sum(raw.values()) <= 0:
        raise HTTPException(status_code=400, detail="Matching weights must sum to a positive number.")
    normalized = orchestrator.matching_agent.set_weights(raw)
    return {"weights": normalized}
