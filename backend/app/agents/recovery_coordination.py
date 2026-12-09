import uuid
from typing import Any, Dict, List

from app.agents.base import utc_now_iso
from app.db.base import DataStore
from app.models.schemas import RecoveryStatus


SAFE_HANDOVER_LOCATIONS: List[str] = [
    "Campus Security Desk (Main Gate)",
    "Central Library Information Counter",
    "Student Union Reception Desk",
    "Administration Block Lost & Found Office",
]


class RecoveryCoordinationAgent:
    """Agent 7: Coordinates safe public campus handovers, dual confirmations, and dispute escalation."""

    AGENT_NAME = "Recovery Coordination Agent"

    def suggest_locations(self, lost_loc: str, found_loc: str) -> List[str]:
        suggestions = list(SAFE_HANDOVER_LOCATIONS)
        combined = f"{lost_loc} {found_loc}".lower()
        if "library" in combined:
            suggestions.remove("Central Library Information Counter")
            suggestions.insert(0, "Central Library Information Counter")
        elif "union" in combined or "cafeteria" in combined:
            suggestions.remove("Student Union Reception Desk")
            suggestions.insert(0, "Student Union Reception Desk")
        return suggestions

    def schedule_handover(
        self,
        store: DataStore,
        match: Dict[str, Any],
        handover_location: str,
        proposed_time: str,
        notes: str = "",
    ) -> Dict[str, Any]:
        existing = store.find_one("recoveries", {"match_id": match["match_id"]})
        if existing:
            updated = store.update(
                "recoveries",
                existing["recovery_id"],
                {
                    "handover_location": handover_location,
                    "proposed_time": proposed_time,
                    "notes": notes,
                    "recovery_status": RecoveryStatus.HANDOVER_SCHEDULED.value,
                },
            )
            return updated or existing

        rec_id = f"REC-{uuid.uuid4().hex[:8].upper()}"
        doc = {
            "recovery_id": rec_id,
            "match_id": match["match_id"],
            "lost_item_id": match["lost_item_id"],
            "found_item_id": match["found_item_id"],
            "handover_location": handover_location,
            "proposed_time": proposed_time,
            "notes": notes,
            "owner_confirmation": False,
            "finder_confirmation": False,
            "admin_approved": False,
            "recovery_status": RecoveryStatus.HANDOVER_SCHEDULED.value,
            "dispute_reason": "",
            "resolution_notes": "",
            "created_at": utc_now_iso(),
            "completed_at": None,
        }
        store.insert("recoveries", rec_id, doc)
        store.update("lost_items", match["lost_item_id"], {"status": RecoveryStatus.HANDOVER_SCHEDULED.value})
        store.update("found_items", match["found_item_id"], {"status": RecoveryStatus.HANDOVER_SCHEDULED.value})
        return doc

    def confirm_handover(
        self,
        store: DataStore,
        recovery: Dict[str, Any],
        actor_role: str,
        confirmed: bool = True,
    ) -> Dict[str, Any]:
        updates: Dict[str, Any] = {}
        if actor_role == "student":
            updates["owner_confirmation"] = confirmed
        elif actor_role == "finder":
            updates["finder_confirmation"] = confirmed
        elif actor_role == "admin":
            updates["admin_approved"] = confirmed

        owner_ok = updates.get("owner_confirmation", recovery.get("owner_confirmation", False))
        finder_ok = updates.get("finder_confirmation", recovery.get("finder_confirmation", False))
        admin_ok = updates.get("admin_approved", recovery.get("admin_approved", False))

        # Only mark RECOVERED after both parties confirm OR administrator explicitly approves
        if (owner_ok and finder_ok) or admin_ok:
            updates["recovery_status"] = RecoveryStatus.RECOVERED.value
            updates["completed_at"] = utc_now_iso()
            store.update("lost_items", recovery["lost_item_id"], {"status": RecoveryStatus.RECOVERED.value})
            store.update("found_items", recovery["found_item_id"], {"status": RecoveryStatus.RECOVERED.value})

        updated = store.update("recoveries", recovery["recovery_id"], updates)
        return updated or recovery
