import uuid
from typing import Optional
from app.agents.base import utc_now_iso
from app.db.base import DataStore


class NotificationAgent:
    """Agent 6: Sends deduplicated, role-appropriate notifications for matches, verifications, and recoveries."""

    AGENT_NAME = "Notification Agent"

    def notify(
        self,
        store: DataStore,
        recipient_id: str,
        notification_type: str,
        message: str,
        related_report_id: str,
        dedupe_key: Optional[str] = None,
    ) -> Optional[dict]:
        if not recipient_id:
            return None

        # Prevent repeated notifications for unchanged matches/events
        if dedupe_key:
            existing = store.list(
                "notifications",
                filters={
                    "recipient_id": recipient_id,
                    "notification_type": notification_type,
                    "related_report_id": related_report_id,
                    "dedupe_key": dedupe_key,
                },
                limit=1,
            )
            if existing:
                return None

        nid = f"NTF-{uuid.uuid4().hex[:8].upper()}"
        doc = {
            "notification_id": nid,
            "recipient_id": recipient_id,
            "notification_type": notification_type,
            "message": message,
            "related_report_id": related_report_id,
            "dedupe_key": dedupe_key or "",
            "read_status": False,
            "created_at": utc_now_iso(),
        }
        store.insert("notifications", nid, doc)
        return doc
