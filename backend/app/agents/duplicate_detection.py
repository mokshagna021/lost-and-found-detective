from typing import Any, Dict, List
from app.services.image_service import compare_image_signatures


def _token_overlap(a: str, b: str) -> float:
    sa = {w.strip(".,!?") for w in (a or "").lower().split() if len(w) > 2}
    sb = {w.strip(".,!?") for w in (b or "").lower().split() if len(w) > 2}
    if not sa or not sb:
        return 0.0
    return (len(sa & sb) / len(sa | sb)) * 100.0


class DuplicateDetectionAgent:
    """Agent 4: Flags possible duplicate lost or found reports for admin review without auto-deleting."""

    AGENT_NAME = "Duplicate Detection Agent"

    def detect(
        self,
        target_report: Dict[str, Any],
        target_vision: Dict[str, Any],
        existing_reports: List[Dict[str, Any]],
        investigations_by_report: Dict[str, Dict[str, Any]],
        id_field: str,
    ) -> List[Dict[str, Any]]:
        target_id = target_report[id_field]
        candidates: List[Dict[str, Any]] = []
        sigs_a = target_vision.get("image_signatures") or []

        for other in existing_reports:
            other_id = other[id_field]
            if other_id == target_id:
                continue
            if other.get("status") == "CLOSED":
                continue

            cat_match = 100.0 if other.get("category") == target_report.get("category") else 0.0
            desc_sim = _token_overlap(
                f"{target_report.get('item_name')} {target_report.get('description')} {target_report.get('distinguishing_features')}",
                f"{other.get('item_name')} {other.get('description')} {other.get('distinguishing_features')}",
            )
            loc_sim = _token_overlap(target_report.get("location", ""), other.get("location", ""))

            other_inv = investigations_by_report.get(other_id, {})
            sigs_b = (other_inv.get("vision_analysis") or {}).get("image_signatures") or []
            img_scores = [compare_image_signatures(sa, sb) for sa in sigs_a for sb in sigs_b]
            img_sim = max(img_scores) if img_scores else None

            if img_sim is not None:
                dup_score = round(0.45 * img_sim + 0.35 * desc_sim + 0.10 * cat_match + 0.10 * loc_sim, 1)
            else:
                dup_score = round(0.60 * desc_sim + 0.25 * cat_match + 0.15 * loc_sim, 1)

            if dup_score >= 68.0:
                candidates.append(
                    {
                        "duplicate_report_id": other_id,
                        "duplicate_item_name": other.get("item_name"),
                        "similarity_score": dup_score,
                        "recommendation": "Recommend admin review / merge candidate (never auto-deleted).",
                        "same_reporter": (
                            target_report.get("user_id") == other.get("user_id")
                            if "user_id" in target_report
                            else target_report.get("finder_id") == other.get("finder_id")
                        ),
                    }
                )

        candidates.sort(key=lambda c: c["similarity_score"], reverse=True)
        return candidates[:5]
