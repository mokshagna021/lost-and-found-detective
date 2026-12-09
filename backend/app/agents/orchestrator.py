import uuid
from typing import Any, Dict, List

from app.agents.base import make_agent_log, utc_now_iso
from app.agents.description_analysis import DescriptionAnalysisAgent
from app.agents.duplicate_detection import DuplicateDetectionAgent
from app.agents.notification_agent import NotificationAgent
from app.agents.ownership_verification import OwnershipVerificationAgent
from app.agents.recovery_coordination import RecoveryCoordinationAgent
from app.agents.smart_matching import SmartMatchingAgent
from app.agents.vision_detective import VisionDetectiveAgent
from app.db.base import DataStore
from app.models.schemas import NotificationType, RecoveryStatus


class CentralAgentOrchestrator:
    """Central multi-agent workflow coordinator for The Lost & Found Detective."""

    def __init__(self) -> None:
        self.vision_agent = VisionDetectiveAgent()
        self.description_agent = DescriptionAnalysisAgent()
        self.matching_agent = SmartMatchingAgent()
        self.duplicate_agent = DuplicateDetectionAgent()
        self.verification_agent = OwnershipVerificationAgent()
        self.notification_agent = NotificationAgent()
        self.recovery_agent = RecoveryCoordinationAgent()

    def _log(self, store: DataStore, agent_name: str, report_id: str, action: str, result: Dict[str, Any], status: str = "completed") -> None:
        log_id = f"LOG-{uuid.uuid4().hex[:8].upper()}"
        store.insert("agent_logs", log_id, make_agent_log(log_id, agent_name, report_id, action, result, status))

    def investigate_report(
        self,
        store: DataStore,
        report_type: str,  # "lost" or "found"
        report: Dict[str, Any],
        image_bytes_list: List[bytes],
    ) -> Dict[str, Any]:
        id_field = "lost_item_id" if report_type == "lost" else "found_item_id"
        report_id = report[id_field]
        timeline: List[Dict[str, Any]] = []

        # Step 1: Report received
        timeline.append(
            {
                "step": 1,
                "title": "Report received",
                "status": "completed",
                "agent": "Central Agent Orchestrator",
                "timestamp": utc_now_iso(),
                "detail": f"{report_type.capitalize()} report {report_id} registered for '{report.get('item_name')}'.",
            }
        )

        # Step 2: Vision Detective Agent analyzes photographs
        vision_res = self.vision_agent.analyze(report, image_bytes_list)
        self._log(
            store,
            self.vision_agent.AGENT_NAME,
            report_id,
            "analyze_photographs",
            {"primary_object": vision_res["primary_object"], "ai_mode": vision_res["ai_mode"]},
        )
        timeline.append(
            {
                "step": 2,
                "title": "Image analyzed",
                "status": "completed",
                "agent": self.vision_agent.AGENT_NAME,
                "timestamp": utc_now_iso(),
                "detail": f"Detected '{vision_res['primary_object']}' with colours {', '.join(vision_res['visible_colours'][:3])} ({vision_res['ai_mode']}).",
            }
        )

        # Step 3: Description Analysis Agent normalizes & classifies
        desc_res = self.description_agent.analyze(report)
        self._log(
            store,
            self.description_agent.AGENT_NAME,
            report_id,
            "analyze_description",
            {"keywords": desc_res["keywords"][:8], "ai_mode": desc_res["ai_mode"]},
        )
        timeline.append(
            {
                "step": 3,
                "title": "Item classified",
                "status": "completed",
                "agent": self.description_agent.AGENT_NAME,
                "timestamp": utc_now_iso(),
                "detail": f"Predicted category '{vision_res['predicted_category']}'; extracted {len(desc_res['keywords'])} keywords and {len(desc_res['synonyms'])} synonyms.",
            }
        )

        # Save partial investigation so duplicate & matching lookups can read it
        all_investigations = {inv["report_id"]: inv for inv in store.list("investigations")}

        # Duplicate Detection Agent check
        same_collection = "lost_items" if report_type == "lost" else "found_items"
        same_reports = store.list(same_collection)
        duplicates = self.duplicate_agent.detect(
            report, vision_res, same_reports, all_investigations, id_field
        )
        self._log(
            store,
            self.duplicate_agent.AGENT_NAME,
            report_id,
            "detect_duplicates",
            {"duplicate_candidates": len(duplicates)},
        )

        # Step 4: Candidate reports retrieved from opposite collection
        opp_collection = "found_items" if report_type == "lost" else "lost_items"
        opp_id_field = "found_item_id" if report_type == "lost" else "lost_item_id"
        candidates = [
            c
            for c in store.list(opp_collection)
            if c.get("status") not in {RecoveryStatus.RECOVERED.value, RecoveryStatus.EXPIRED.value, "CLOSED"}
        ]
        timeline.append(
            {
                "step": 4,
                "title": "Candidate reports retrieved",
                "status": "completed",
                "agent": "Central Agent Orchestrator",
                "timestamp": utc_now_iso(),
                "detail": f"Retrieved {len(candidates)} active {opp_collection.replace('_', ' ')} for comparison.",
            }
        )

        # Step 5: Smart Matching Agent compares candidates
        generated_matches: List[Dict[str, Any]] = []
        for cand in candidates:
            cand_id = cand[opp_id_field]
            cand_inv = all_investigations.get(cand_id, {})
            cand_vision = cand_inv.get("vision_analysis") or self.vision_agent.analyze(cand, [])
            cand_desc = cand_inv.get("description_analysis") or self.description_agent.analyze(cand)

            if report_type == "lost":
                lost_r, found_r = report, cand
                lost_v, found_v = vision_res, cand_vision
                lost_d, found_d = desc_res, cand_desc
            else:
                lost_r, found_r = cand, report
                lost_v, found_v = cand_vision, vision_res
                lost_d, found_d = cand_desc, desc_res

            comp = self.matching_agent.compare(lost_r, found_r, lost_v, found_v, lost_d, found_d)
            if comp["overall_score"] >= 35.0:
                existing_match = store.find_one(
                    "matches",
                    {"lost_item_id": lost_r["lost_item_id"], "found_item_id": found_r["found_item_id"]},
                )
                if existing_match:
                    updated_m = store.update(
                        "matches",
                        existing_match["match_id"],
                        {
                            "visual_similarity": comp["visual_similarity"],
                            "description_similarity": comp["description_similarity"],
                            "distinguishing_feature_score": comp["distinguishing_feature_score"],
                            "location_score": comp["location_score"],
                            "time_score": comp["time_score"],
                            "category_score": comp["category_score"],
                            "overall_score": comp["overall_score"],
                            "confidence_band": comp["confidence_band"],
                            "reasoning": comp["reasoning"],
                            "ai_mode": comp["ai_mode"],
                        },
                    )
                    match_doc = updated_m or existing_match
                else:
                    match_id = f"MTH-{uuid.uuid4().hex[:8].upper()}"
                    match_doc = {
                        "match_id": match_id,
                        "lost_item_id": lost_r["lost_item_id"],
                        "found_item_id": found_r["found_item_id"],
                        "visual_similarity": comp["visual_similarity"],
                        "description_similarity": comp["description_similarity"],
                        "distinguishing_feature_score": comp["distinguishing_feature_score"],
                        "location_score": comp["location_score"],
                        "time_score": comp["time_score"],
                        "category_score": comp["category_score"],
                        "overall_score": comp["overall_score"],
                        "confidence_band": comp["confidence_band"],
                        "reasoning": comp["reasoning"],
                        "ai_mode": comp["ai_mode"],
                        "status": "pending",
                        "created_at": utc_now_iso(),
                    }
                    store.insert("matches", match_id, match_doc)
                generated_matches.append(match_doc)

        generated_matches.sort(key=lambda m: m["overall_score"], reverse=True)
        self._log(
            store,
            self.matching_agent.AGENT_NAME,
            report_id,
            "compare_candidates",
            {"candidates_evaluated": len(candidates), "matches_discovered": len(generated_matches)},
        )
        timeline.append(
            {
                "step": 5,
                "title": "Similarity comparison completed",
                "status": "completed",
                "agent": self.matching_agent.AGENT_NAME,
                "timestamp": utc_now_iso(),
                "detail": f"Identified {len(generated_matches)} candidate match(es) above threshold.",
            }
        )

        # Step 6 & 7: Prepare verification readiness & notify owners/finders for promising matches (>=50%)
        promising = [m for m in generated_matches if m["overall_score"] >= 50.0]
        if promising:
            store.update(same_collection, report_id, {"status": RecoveryStatus.MATCH_FOUND.value})
            timeline.append(
                {
                    "step": 6,
                    "title": "Ownership verification initiated",
                    "status": "completed",
                    "agent": self.verification_agent.AGENT_NAME,
                    "timestamp": utc_now_iso(),
                    "detail": f"Top match {promising[0]['match_id']} ({promising[0]['overall_score']}%) flagged ready for ownership verification.",
                }
            )
            notified_count = 0
            for m in promising[:3]:
                lost_doc = store.get("lost_items", m["lost_item_id"])
                found_doc = store.get("found_items", m["found_item_id"])
                if lost_doc:
                    if lost_doc.get("status") == RecoveryStatus.REPORTED.value:
                        store.update("lost_items", lost_doc["lost_item_id"], {"status": RecoveryStatus.MATCH_FOUND.value})
                    ntf = self.notification_agent.notify(
                        store,
                        recipient_id=lost_doc["user_id"],
                        notification_type=NotificationType.NEW_MATCH.value,
                        message=(
                            f"Potential match ({m['overall_score']}% — {m['confidence_band']}) found for your lost "
                            f"'{lost_doc['item_name']}' ({m['lost_item_id']})."
                        ),
                        related_report_id=m["lost_item_id"],
                        dedupe_key=f"{m['match_id']}:{int(m['overall_score'])}",
                    )
                    if ntf:
                        notified_count += 1
                if found_doc:
                    if found_doc.get("status") == RecoveryStatus.REPORTED.value:
                        store.update("found_items", found_doc["found_item_id"], {"status": RecoveryStatus.MATCH_FOUND.value})
                    self.notification_agent.notify(
                        store,
                        recipient_id=found_doc["finder_id"],
                        notification_type=NotificationType.NEW_MATCH.value,
                        message=(
                            f"AI Detective linked found item '{found_doc['item_name']}' ({m['found_item_id']}) "
                            f"to a lost report ({m['overall_score']}% confidence)."
                        ),
                        related_report_id=m["found_item_id"],
                        dedupe_key=f"{m['match_id']}:{int(m['overall_score'])}",
                    )
            self._log(
                store,
                self.notification_agent.AGENT_NAME,
                report_id,
                "notify_promising_matches",
                {"notifications_sent": notified_count},
            )
            timeline.append(
                {
                    "step": 7,
                    "title": "User notified",
                    "status": "completed",
                    "agent": self.notification_agent.AGENT_NAME,
                    "timestamp": utc_now_iso(),
                    "detail": "Dispatched deduplicated match alert(s) to relevant owner/finder.",
                }
            )
        else:
            timeline.append(
                {
                    "step": 6,
                    "title": "Ownership verification initiated",
                    "status": "pending",
                    "agent": self.verification_agent.AGENT_NAME,
                    "timestamp": utc_now_iso(),
                    "detail": "Awaiting stronger match (>=50%) before initiating ownership verification.",
                }
            )
            timeline.append(
                {
                    "step": 7,
                    "title": "User notified",
                    "status": "pending",
                    "agent": self.notification_agent.AGENT_NAME,
                    "timestamp": utc_now_iso(),
                    "detail": "Monitoring incoming campus reports; user will be alerted automatically when a promising match appears.",
                }
            )

        # Persist complete investigation record (without large raw embedding vectors if massive, keep compact)
        desc_to_store = dict(desc_res)
        if desc_to_store.get("embedding"):
            desc_to_store["embedding"] = desc_to_store["embedding"][:64]

        inv_doc = {
            "report_id": report_id,
            "report_type": report_type,
            "vision_analysis": vision_res,
            "description_analysis": desc_to_store,
            "duplicate_candidates": duplicates,
            "timeline": timeline,
            "match_ids": [m["match_id"] for m in generated_matches],
            "ai_mode": vision_res["ai_mode"],
            "updated_at": utc_now_iso(),
            "created_at": utc_now_iso(),
        }
        store.insert("investigations", report_id, inv_doc)
        return inv_doc


orchestrator = CentralAgentOrchestrator()
