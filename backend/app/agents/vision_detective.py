from typing import Any, Dict, List
from app.agents.base import sanitize_str_list
from app.services.gemini_client import GeminiClientError, gemini_client
from app.services.image_service import extract_image_signature


class VisionDetectiveAgent:
    """Agent 1: Analyzes uploaded item photographs with Gemini multimodal vision or local image signatures."""

    AGENT_NAME = "Vision Detective Agent"

    def analyze(
        self,
        report: Dict[str, Any],
        image_bytes_list: List[bytes],
    ) -> Dict[str, Any]:
        signatures = []
        detected_colors: List[str] = []
        for img_bytes in image_bytes_list:
            try:
                sig = extract_image_signature(img_bytes)
                signatures.append(sig)
                for c in sig.get("dominant_colors", []):
                    if c not in detected_colors:
                        detected_colors.append(c)
            except Exception:
                continue

        if gemini_client.is_configured and image_bytes_list:
            prompt = (
                "You are the Vision Detective Agent for a campus Lost & Found platform. "
                "Analyze the uploaded item image(s) objectively. Never guess hidden serial numbers or private IDs. "
                "Return strict JSON with keys: "
                "primary_object (string), predicted_category (one of: Electronics, Identity Cards, Wallets and Purses, "
                "Books and Notebooks, Bags, Clothing, Jewellery, Keys, Accessories, Other), "
                "visible_colours (array of strings), identified_brand (string or 'Not Visible'), "
                "visual_characteristics (array of short strings), distinguishing_features (array of short strings), "
                "structured_visual_description (string, 2 sentences), confidence_note (string)."
            )
            try:
                raw = gemini_client.generate_structured_json(prompt=prompt, image_bytes_list=image_bytes_list)
                return {
                    "primary_object": str(raw.get("primary_object") or report.get("item_name") or "Unknown Item")[:120],
                    "predicted_category": str(raw.get("predicted_category") or report.get("category") or "Other"),
                    "visible_colours": sanitize_str_list(raw.get("visible_colours")) or detected_colors or [report.get("colour", "Unknown")],
                    "identified_brand": str(raw.get("identified_brand") or report.get("brand") or "Not Visible")[:80],
                    "visual_characteristics": sanitize_str_list(raw.get("visual_characteristics")),
                    "distinguishing_features": sanitize_str_list(raw.get("distinguishing_features")),
                    "structured_visual_description": str(raw.get("structured_visual_description") or "")[:600],
                    "confidence_note": str(raw.get("confidence_note") or "Analyzed via live Gemini multimodal vision."),
                    "image_signatures": signatures,
                    "ai_mode": "gemini",
                }
            except GeminiClientError:
                pass

        # Clearly labelled Demo / Local Heuristic mode (never pretends to be live Gemini)
        reported_colour = str(report.get("colour") or "").strip()
        combined_colors = list(detected_colors)
        if reported_colour and reported_colour not in combined_colors:
            combined_colors.insert(0, reported_colour)

        features = [
            f.strip()
            for f in str(report.get("distinguishing_features") or "").split(",")
            if f.strip()
        ]
        brand = str(report.get("brand") or "Not Visible").strip() or "Not Visible"
        category = str(report.get("category") or "Other")
        item_name = str(report.get("item_name") or "Unidentified Belonging")

        visual_chars = []
        if combined_colors:
            visual_chars.append(f"Primary colour tone: {', '.join(combined_colors[:3])}")
        if signatures:
            visual_chars.append(f"Image resolution: {signatures[0].get('dimensions', 'verified')}")
            visual_chars.append("Perceptual dHash & colour histogram computed")
        else:
            visual_chars.append("Text-assisted visual profile (no binary photo uploaded)")

        return {
            "primary_object": item_name,
            "predicted_category": category,
            "visible_colours": combined_colors or ["Unknown"],
            "identified_brand": brand,
            "visual_characteristics": visual_chars,
            "distinguishing_features": features[:8] if features else ["No unique surface marks extracted"],
            "structured_visual_description": (
                f"Visual profile for {item_name} ({category}) showing {', '.join(combined_colors[:2]) or 'neutral'} tones"
                + (f" and brand marking '{brand}'" if brand.lower() not in {"unknown", "not visible", "none", ""} else "")
                + (f". Notable traits: {', '.join(features[:3])}." if features else ".")
            ),
            "confidence_note": (
                "Demo Heuristic Mode (no live GEMINI_API_KEY configured): extracted from Pillow colour/dHash "
                "inspection and structured report attributes."
            ),
            "image_signatures": signatures,
            "ai_mode": "demo_heuristic",
        }
