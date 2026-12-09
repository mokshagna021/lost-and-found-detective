import re
from typing import Any, Dict, List
from app.agents.base import sanitize_str_list
from app.services.gemini_client import GeminiClientError, gemini_client


_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with",
    "is", "was", "were", "are", "be", "been", "it", "its", "my", "i", "near", "around",
    "this", "that", "very", "some", "lost", "found", "item", "has", "have", "had", "from",
}

_SYNONYM_GROUPS = [
    {"wallet", "billfold", "purse", "cardholder", "bifold", "clutch", "leather"},
    {"bottle", "flask", "hydroflask", "thermos", "tumbler", "canteen", "waterbottle"},
    {"bag", "backpack", "rucksack", "satchel", "tote", "sleeve", "laptopbag", "messenger"},
    {"laptop", "macbook", "notebook", "ultrabook", "computer", "chromebook"},
    {"id", "identity", "card", "badge", "smartcard", "studentid", "pass"},
    {"keys", "keychain", "keyring", "fob", "lanyard"},
    {"phone", "smartphone", "iphone", "android", "mobile", "handset"},
    {"earbuds", "airpods", "headphones", "earphones", "headset"},
    {"glasses", "spectacles", "eyeglasses", "sunglasses", "frames"},
    {"watch", "smartwatch", "timepiece", "wristwatch"},
    {"notebook", "journal", "diary", "binder", "textbook", "book"},
    {"sticker", "decal", "emblem", "patch", "logo", "badge"},
    {"stitching", "seam", "stitch", "thread"},
    {"clasp", "clip", "buckle", "snap"},
    {"scratch", "scuff", "dent", "crack", "chip", "mark"},
    {"blue", "navy", "cobalt", "azure", "cyan", "teal"},
    {"black", "dark", "charcoal", "ebony", "obsidian"},
]


def _tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in _STOPWORDS]


def expand_synonyms(tokens: List[str]) -> List[str]:
    expanded = set(tokens)
    for tok in tokens:
        for group in _SYNONYM_GROUPS:
            if tok in group:
                expanded.update(group)
    return sorted(expanded)


class DescriptionAnalysisAgent:
    """Agent 2: Extracts keywords, synonyms, conflicts, and semantic embeddings from text."""

    AGENT_NAME = "Description Analysis Agent"

    def analyze(self, report: Dict[str, Any]) -> Dict[str, Any]:
        combined_text = " ".join(
            str(report.get(field) or "")
            for field in ("item_name", "category", "brand", "colour", "description", "distinguishing_features", "additional_info", "additional_notes")
        ).strip()

        embedding = gemini_client.embed_text(combined_text)

        if gemini_client.is_configured:
            prompt = (
                "You are the Description Analysis Agent for a campus Lost & Found system. "
                "Analyze this report text and return strict JSON with keys: "
                "keywords (array of strings), item_characteristics (array of strings), "
                "synonyms (array of related item terms), normalized_summary (string, concise neutral summary), "
                "conflicting_claims (array of strings if any contradictions appear, else empty array).\n\n"
                f"Report text:\n{combined_text}"
            )
            try:
                raw = gemini_client.generate_structured_json(prompt=prompt)
                keywords = sanitize_str_list(raw.get("keywords"), limit=15)
                synonyms = sanitize_str_list(raw.get("synonyms"), limit=15)
                tokens = _tokenize(combined_text)
                semantic_tokens = sorted(set(tokens + [k.lower() for k in keywords] + [s.lower() for s in synonyms]))
                return {
                    "keywords": keywords or tokens[:10],
                    "item_characteristics": sanitize_str_list(raw.get("item_characteristics"), limit=10),
                    "synonyms": synonyms,
                    "normalized_summary": str(raw.get("normalized_summary") or combined_text[:280]),
                    "conflicting_claims": sanitize_str_list(raw.get("conflicting_claims"), limit=5),
                    "semantic_tokens": semantic_tokens,
                    "embedding": embedding,
                    "ai_mode": "gemini",
                }
            except GeminiClientError:
                pass

        # Local NLP Heuristic mode
        tokens = _tokenize(combined_text)
        unique_keywords: List[str] = []
        for t in tokens:
            if t not in unique_keywords:
                unique_keywords.append(t)

        expanded = expand_synonyms(unique_keywords)
        synonym_only = [s for s in expanded if s not in unique_keywords][:12]

        # Simple conflict detection (e.g. multiple distinct primary colors claimed)
        color_words = {"black", "white", "red", "blue", "green", "yellow", "pink", "brown", "silver", "gold"}
        found_colors = [c for c in color_words if c in unique_keywords]
        conflicts = []
        if len(found_colors) >= 3:
            conflicts.append(f"Multiple distinct colours mentioned ({', '.join(found_colors)}); verify primary vs accent colour.")

        characteristics = []
        if report.get("colour"):
            characteristics.append(f"Colour: {report['colour']}")
        if report.get("brand") and str(report["brand"]).lower() not in {"unknown", "not visible", ""}:
            characteristics.append(f"Brand: {report['brand']}")
        if report.get("distinguishing_features"):
            characteristics.append(f"Features: {str(report['distinguishing_features'])[:100]}")

        return {
            "keywords": unique_keywords[:14],
            "item_characteristics": characteristics,
            "synonyms": synonym_only,
            "normalized_summary": f"{report.get('colour', '')} {report.get('item_name', '')} — {str(report.get('description', ''))[:200]}".strip(),
            "conflicting_claims": conflicts,
            "semantic_tokens": expanded,
            "embedding": embedding,
            "ai_mode": "demo_heuristic",
        }
