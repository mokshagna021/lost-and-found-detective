from datetime import datetime
from typing import Any, Dict, List, Tuple

from app.core.config import get_settings
from app.services.gemini_client import GeminiClientError, gemini_client
from app.services.image_service import compare_image_signatures


_LOCATION_CLUSTERS = {
    "library": {"library", "reading room", "study hall", "central library", "archive", "floor"},
    "cafeteria": {"cafeteria", "canteen", "dining", "food court", "cafe", "coffee"},
    "sports": {"sports", "gym", "stadium", "field", "court", "track", "athletic"},
    "engineering": {"engineering", "cs", "computer", "lab", "science", "academic", "lecture", "hall"},
    "union": {"student union", "auditorium", "courtyard", "quad", "plaza", "atrium"},
    "dorm": {"hostel", "dorm", "residence", "housing"},
}

_RELATED_CATEGORIES = {
    ("Wallets and Purses", "Accessories"),
    ("Wallets and Purses", "Identity Cards"),
    ("Bags", "Accessories"),
    ("Electronics", "Accessories"),
    ("Keys", "Accessories"),
}


def _jaccard(a: List[str], b: List[str]) -> float:
    sa = {x.lower() for x in a if x}
    sb = {x.lower() for x in b if x}
    if not sa or not sb:
        return 0.0
    inter = len(sa & sb)
    return ((2.0 * inter) / (len(sa) + len(sb))) * 100.0


def _cosine(vec_a: List[float], vec_b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(vec_a, vec_b))
    ma = sum(x * x for x in vec_a) ** 0.5
    mb = sum(y * y for y in vec_b) ** 0.5
    if ma == 0 or mb == 0:
        return 0.0
    return max(0.0, min(100.0, (dot / (ma * mb)) * 100.0))


def _location_compatibility(loc_a: str, loc_b: str) -> Tuple[float, str]:
    la = (loc_a or "").lower().strip()
    lb = (loc_b or "").lower().strip()
    if not la or not lb:
        return 35.0, "Location partially unspecified."
    if la == lb or la in lb or lb in la:
        return 98.0, f"Exact/direct campus zone match ({loc_a} & {loc_b})."

    zone_a = {z for z, words in _LOCATION_CLUSTERS.items() if any(w in la for w in words)}
    zone_b = {z for z, words in _LOCATION_CLUSTERS.items() if any(w in lb for w in words)}
    if zone_a & zone_b:
        return 84.0, f"Same campus sector ({', '.join(zone_a & zone_b)})."

    # Adjacent common student paths
    if ("library" in zone_a and "union" in zone_b) or ("union" in zone_a and "library" in zone_b):
        return 62.0, "Adjacent high-footfall campus buildings."
    if ("cafeteria" in zone_a and "sports" in zone_b) or ("sports" in zone_a and "cafeteria" in zone_b):
        return 42.0, "Different campus wings (Cafeteria vs Sports Area); item could have been moved."
    return 30.0, f"Distinct campus areas ({loc_a} vs {loc_b})."


def _parse_dt(date_str: str, time_str: str) -> datetime | None:
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            raw = f"{date_str.strip()} {time_str.strip()}" if fmt.endswith("%M") else date_str.strip()
            return datetime.strptime(raw, fmt)
        except Exception:
            continue
    return None


def _time_compatibility(lost_date: str, lost_time: str, found_date: str, found_time: str) -> Tuple[float, str]:
    dt_lost = _parse_dt(lost_date, lost_time)
    dt_found = _parse_dt(found_date, found_time)
    if not dt_lost or not dt_found:
        return 50.0, "Approximate time comparison (unstructured timestamps)."

    diff_hours = (dt_found - dt_lost).total_seconds() / 3600.0
    if diff_hours < -48:
        return 12.0, "Chronological conflict: found date is more than 2 days before reported lost date."
    if diff_hours < 0:
        return 68.0, "Found slightly before user's estimated lost timestamp (possible memory offset)."
    if diff_hours <= 6:
        return 98.0, f"Found within {max(0, round(diff_hours, 1))} hours of loss."
    if diff_hours <= 24:
        return 88.0, "Found within 24 hours of reported loss."
    if diff_hours <= 72:
        return 74.0, "Found within 3 days of reported loss."
    if diff_hours <= 168:
        return 55.0, "Found within 1 week of loss."
    return 30.0, "Found more than 1 week after reported loss."


def _category_compatibility(cat_a: str, cat_b: str) -> float:
    if cat_a == cat_b:
        return 100.0
    if (cat_a, cat_b) in _RELATED_CATEGORIES or (cat_b, cat_a) in _RELATED_CATEGORIES:
        return 55.0
    return 10.0


def confidence_band(score: float) -> str:
    if score >= 80.0:
        return "High Confidence (80-100%)"
    if score >= 50.0:
        return "Medium Confidence (50-79%)"
    return "Low Confidence (<50%)"


class SmartMatchingAgent:
    """Agent 3: Weighted heuristic matching engine combining image, text, feature, location, time, and category signals."""

    AGENT_NAME = "Smart Matching Agent"

    def __init__(self) -> None:
        self._override_weights: Dict[str, float] | None = None

    def set_weights(self, weights: Dict[str, float]) -> Dict[str, float]:
        total = sum(weights.values())
        if total <= 0:
            raise ValueError("Matching weights must sum to a positive value.")
        normalized = {k: round((v / total) * 100.0, 2) for k, v in weights.items()}
        self._override_weights = normalized
        return normalized

    def get_weights(self) -> Dict[str, float]:
        return self._override_weights or get_settings().matching_weights

    def compare(
        self,
        lost_report: Dict[str, Any],
        found_report: Dict[str, Any],
        lost_vision: Dict[str, Any],
        found_vision: Dict[str, Any],
        lost_desc: Dict[str, Any],
        found_desc: Dict[str, Any],
    ) -> Dict[str, Any]:
        weights = self.get_weights()

        # 1. Visual similarity (separate image signature + vision attribute signals)
        sigs_a = lost_vision.get("image_signatures") or []
        sigs_b = found_vision.get("image_signatures") or []
        perceptual_scores = [
            compare_image_signatures(sa, sb)
            for sa in sigs_a
            for sb in sigs_b
        ]
        pixel_sim = max(perceptual_scores) if perceptual_scores else None

        vis_colors_a = [c.lower() for c in lost_vision.get("visible_colours", [])] + [str(lost_report.get("colour", "")).lower()]
        vis_colors_b = [c.lower() for c in found_vision.get("visible_colours", [])] + [str(found_report.get("colour", "")).lower()]
        color_sim = _jaccard(vis_colors_a, vis_colors_b)

        vis_obj_sim = _jaccard(
            str(lost_vision.get("primary_object", "")).split() + lost_vision.get("visual_characteristics", []),
            str(found_vision.get("primary_object", "")).split() + found_vision.get("visual_characteristics", []),
        )
        brand_a = str(lost_vision.get("identified_brand") or lost_report.get("brand") or "").lower().strip()
        brand_b = str(found_vision.get("identified_brand") or found_report.get("brand") or "").lower().strip()
        brand_bonus = 0.0
        if brand_a and brand_b and brand_a not in {"unknown", "not visible", "none"} and brand_b not in {"unknown", "not visible", "none"}:
            brand_bonus = 100.0 if brand_a == brand_b else 10.0

        attr_visual = 0.45 * color_sim + 0.35 * vis_obj_sim + 0.20 * brand_bonus
        visual_similarity = round(0.50 * pixel_sim + 0.50 * attr_visual, 2) if pixel_sim is not None else round(attr_visual, 2)

        # 2. Description similarity (separate embedding + semantic token signals)
        emb_a = lost_desc.get("embedding")
        emb_b = found_desc.get("embedding")
        token_sim = _jaccard(lost_desc.get("semantic_tokens", []), found_desc.get("semantic_tokens", []))
        kw_sim = _jaccard(lost_desc.get("keywords", []), found_desc.get("keywords", []))
        lexical_sim = 0.55 * kw_sim + 0.45 * token_sim
        if emb_a and emb_b and len(emb_a) == len(emb_b):
            emb_sim = _cosine(emb_a, emb_b)
            description_similarity = round(0.60 * emb_sim + 0.40 * lexical_sim, 2)
        else:
            description_similarity = round(lexical_sim, 2)

        # 3. Distinguishing features similarity
        feat_tokens_a = (
            str(lost_report.get("distinguishing_features", "")).replace(",", " ").split()
            + " ".join(lost_vision.get("distinguishing_features", [])).split()
        )
        feat_tokens_b = (
            str(found_report.get("distinguishing_features", "")).replace(",", " ").split()
            + " ".join(found_vision.get("distinguishing_features", [])).split()
        )
        distinguishing_feature_score = round(_jaccard(feat_tokens_a, feat_tokens_b), 2)

        # 4. Location & Time & Category
        location_score, loc_reason = _location_compatibility(
            lost_report.get("location", ""), found_report.get("location", "")
        )
        time_score, time_reason = _time_compatibility(
            lost_report.get("lost_date", ""),
            lost_report.get("lost_time", ""),
            found_report.get("found_date", ""),
            found_report.get("found_time", ""),
        )
        category_score = _category_compatibility(
            lost_report.get("category", ""), found_report.get("category", "")
        )

        weighted_score = (
            visual_similarity * (weights["visual_similarity"] / 100.0)
            + description_similarity * (weights["description_similarity"] / 100.0)
            + distinguishing_feature_score * (weights["distinguishing_features"] / 100.0)
            + location_score * (weights["location_compatibility"] / 100.0)
            + time_score * (weights["time_compatibility"] / 100.0)
            + category_score * (weights["category_compatibility"] / 100.0)
        )

        # Safety Rule: Never rely on location or time alone to claim an item match
        weak_intrinsic = visual_similarity < 22 and description_similarity < 22 and distinguishing_feature_score < 20
        if weak_intrinsic:
            weighted_score = min(weighted_score, 26.0)

        # Safety Rule: Category alone never implies identical objects
        if category_score == 100 and visual_similarity < 35 and distinguishing_feature_score < 25:
            weighted_score = min(weighted_score, 54.0)

        overall_score = round(max(0.0, min(100.0, weighted_score)), 1)
        band = confidence_band(overall_score)

        reasons = [
            f"Visual signal ({visual_similarity:.0f}%): compared colours ({', '.join(vis_colors_a[:2])} vs {', '.join(vis_colors_b[:2])}) and object structure.",
            f"Description signal ({description_similarity:.0f}%): evaluated semantic keywords and campus item synonyms.",
            f"Distinguishing features ({distinguishing_feature_score:.0f}%): checked markings, stickers, wear, and accessories.",
            f"Location ({location_score:.0f}%): {loc_reason}",
            f"Time ({time_score:.0f}%): {time_reason}",
            f"Category ({category_score:.0f}%): '{lost_report.get('category')}' vs '{found_report.get('category')}' (Note: shared category alone never confirms identity).",
        ]
        if weak_intrinsic:
            reasons.append("Safety guard applied: location/time alignment alone cannot establish a match without visual or descriptive evidence.")

        ai_mode = "gemini" if (gemini_client.is_configured and (lost_vision.get("ai_mode") == "gemini" or found_vision.get("ai_mode") == "gemini")) else "demo_heuristic"

        # Optional Gemini concise detective rationale for strong/medium candidates
        if gemini_client.is_configured and overall_score >= 45:
            try:
                prompt = (
                    "Provide a 2-sentence objective detective comparison rationale for these two campus Lost & Found reports. "
                    "Never claim certainty or identical identity solely from category, location, or time. "
                    "Return JSON with key 'summary_reason' (string).\n"
                    f"Lost: {lost_report.get('item_name')} | {lost_report.get('colour')} | {lost_report.get('distinguishing_features')} | {lost_report.get('location')}\n"
                    f"Found: {found_report.get('item_name')} | {found_report.get('colour')} | {found_report.get('distinguishing_features')} | {found_report.get('location')}\n"
                    f"Heuristic scores: visual={visual_similarity}, desc={description_similarity}, features={distinguishing_feature_score}, overall={overall_score}"
                )
                resp = gemini_client.generate_structured_json(prompt=prompt)
                if resp.get("summary_reason"):
                    reasons.insert(0, str(resp["summary_reason"])[:320])
                    ai_mode = "gemini"
            except GeminiClientError:
                pass

        return {
            "visual_similarity": round(visual_similarity, 1),
            "description_similarity": round(description_similarity, 1),
            "distinguishing_feature_score": round(distinguishing_feature_score, 1),
            "location_score": round(location_score, 1),
            "time_score": round(time_score, 1),
            "category_score": round(category_score, 1),
            "overall_score": overall_score,
            "confidence_band": band,
            "weights_used": weights,
            "reasoning": reasons,
            "ai_mode": ai_mode,
            "disclaimer": "Confidence score is a preliminary heuristic ranking band, not a calibrated probability or proof of ownership.",
        }
