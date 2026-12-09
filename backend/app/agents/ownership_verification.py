import re
import uuid
from typing import Any, Dict, List, Tuple

from app.core.security import decrypt_confidential_data, encrypt_confidential_data, redact_sensitive_text
from app.models.schemas import ItemCategory, VerificationStatus
from app.services.gemini_client import GeminiClientError, gemini_client


HIGH_RISK_CATEGORIES = {
    ItemCategory.IDENTITY_CARDS.value,
    ItemCategory.WALLETS_AND_PURSES.value,
    ItemCategory.ELECTRONICS.value,
    ItemCategory.JEWELLERY.value,
}


def _tokens(text: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) > 2}


class OwnershipVerificationAgent:
    """Agent 5: Generates non-leading private ownership questions and scores claimant responses safely."""

    AGENT_NAME = "Ownership Verification Agent"

    def generate_questions(
        self,
        lost_report: Dict[str, Any],
        found_report: Dict[str, Any],
        match: Dict[str, Any],
    ) -> Tuple[List[Dict[str, str]], str, bool]:
        """Return (public_questions, encrypted_expected_answers, high_risk)."""
        category = str(lost_report.get("category") or found_report.get("category") or "Other")
        high_risk = category in HIGH_RISK_CATEGORIES or float(match.get("overall_score", 0)) < 75.0

        secret_lost = str(lost_report.get("confidential_clues") or "").strip()
        secret_found = str(found_report.get("confidential_details") or "").strip()
        private_context = f"{secret_lost} | {secret_found} | {found_report.get('distinguishing_features', '')}"

        if gemini_client.is_configured:
            prompt = (
                "You are the Ownership Verification Agent. Generate 3 specific, non-leading verification questions "
                "to confirm rightful ownership of a campus lost item. "
                "STRICT RULES: Never ask for full ID numbers, passwords, or biometric/face data. "
                "Never reveal expected answers inside the question text. "
                "Return strict JSON with key 'items': array of objects with 'question' (string) and 'expected_clue' (string).\n\n"
                f"Category: {category}\n"
                f"Found item public info: {found_report.get('item_name')}, colour={found_report.get('colour')}\n"
                f"Confidential reference details: {redact_sensitive_text(private_context)}"
            )
            try:
                raw = gemini_client.generate_structured_json(prompt=prompt)
                items = raw.get("items") or []
                if isinstance(items, list) and len(items) >= 2:
                    pub_qs = []
                    expected = []
                    for idx, it in enumerate(items[:4], start=1):
                        qid = f"q_{idx}_{uuid.uuid4().hex[:6]}"
                        q_text = redact_sensitive_text(str(it.get("question", "")).strip())
                        ans = str(it.get("expected_clue", "")).strip()
                        if q_text and ans:
                            pub_qs.append({"question_id": qid, "question": q_text})
                            expected.append({"question_id": qid, "expected": ans})
                    if len(pub_qs) >= 2:
                        return pub_qs, encrypt_confidential_data(expected), high_risk
            except GeminiClientError:
                pass

        # Deterministic category-aware template questions anchored on confidential/non-public clues
        questions_spec: List[Tuple[str, str]] = []
        if secret_found or secret_lost:
            questions_spec.append(
                (
                    "Describe any specific hidden marking, sticker, inner lining colour, or confidential item detail not listed publicly.",
                    f"{secret_found} {secret_lost}".strip(),
                )
            )
        if category == ItemCategory.WALLETS_AND_PURSES.value:
            questions_spec.extend(
                [
                    (
                        "What non-sensitive items or cards (brand/type only, NO card numbers) are inside the wallet or pocket?",
                        f"{secret_found} {secret_lost} {lost_report.get('additional_info', '')}".strip() or "student card transit receipt",
                    ),
                    (
                        "What is the interior colour, zipper style, or wear pattern on the inside fold?",
                        f"{found_report.get('distinguishing_features', '')} {lost_report.get('distinguishing_features', '')}",
                    ),
                ]
            )
        elif category == ItemCategory.BAGS.value:
            questions_spec.extend(
                [
                    (
                        "Approximately how many objects or notebooks are inside the main compartment, and name one non-sensitive item.",
                        f"{secret_found} {secret_lost} {lost_report.get('additional_info', '')}".strip() or "charger notebook",
                    ),
                    (
                        "Describe the exact placement or design of any sticker, pin, or keychain attached to the bag.",
                        f"{found_report.get('distinguishing_features', '')} {lost_report.get('distinguishing_features', '')}",
                    ),
                ]
            )
        elif category == ItemCategory.IDENTITY_CARDS.value:
            questions_spec.extend(
                [
                    (
                        "What colour lanyard, sleeve, or sticker (if any) was attached to the card holder? (Do NOT enter your ID number.)",
                        f"{found_report.get('distinguishing_features', '')} {secret_found} {secret_lost}".strip(),
                    ),
                    (
                        "What exact campus building room or desk did you last swipe or use the card before losing it?",
                        f"{lost_report.get('location', '')} {lost_report.get('additional_info', '')}".strip(),
                    ),
                ]
            )
        else:
            questions_spec.extend(
                [
                    (
                        "Describe any unique scratch, sticker, engraving, or surface defect and where it is located.",
                        f"{found_report.get('distinguishing_features', '')} {lost_report.get('distinguishing_features', '')}",
                    ),
                    (
                        "What brand or subtle secondary colour detail appears on the underside or interior of the item?",
                        f"{found_report.get('brand', '')} {found_report.get('colour', '')} {secret_found}".strip(),
                    ),
                ]
            )

        questions_spec.append(
            (
                "Roughly what time window and specific landmark within the campus area did you last have possession of the item?",
                f"{lost_report.get('location', '')} {lost_report.get('lost_time', '')}".strip(),
            )
        )

        pub_qs = []
        expected = []
        for idx, (q_text, exp_text) in enumerate(questions_spec[:4], start=1):
            qid = f"q_{idx}_{uuid.uuid4().hex[:6]}"
            pub_qs.append({"question_id": qid, "question": q_text})
            expected.append({"question_id": qid, "expected": exp_text or found_report.get("colour", "")})

        return pub_qs, encrypt_confidential_data(expected), high_risk

    def evaluate_responses(
        self,
        verification_doc: Dict[str, Any],
        responses: List[Dict[str, str]],
        match: Dict[str, Any],
    ) -> Dict[str, Any]:
        expected_list = decrypt_confidential_data(verification_doc.get("encrypted_or_protected_answers", ""))
        expected_map = {item["question_id"]: item["expected"] for item in expected_list if "question_id" in item}

        flagged_reasons: List[str] = []
        per_question_scores: List[float] = []

        for resp in responses:
            qid = resp["question_id"]
            ans = resp["answer"].strip()
            exp = expected_map.get(qid, "")

            # Check if claimant accidentally pasted sensitive numeric IDs
            if re.search(r"\b\d{8,16}\b", ans):
                flagged_reasons.append("Claimant included a long numeric string; redacted for privacy.")

            if len(ans) < 3 or ans.lower() in {"idk", "dont know", "not sure", "yes", "no", "maybe"}:
                per_question_scores.append(15.0)
                flagged_reasons.append("Vague or non-specific answer detected.")
                continue

            ans_toks = _tokens(ans)
            exp_toks = _tokens(exp)
            if not exp_toks:
                per_question_scores.append(65.0 if len(ans_toks) >= 2 else 40.0)
            else:
                overlap = len(ans_toks & exp_toks)
                recall = overlap / max(1, min(len(exp_toks), 4))
                per_question_scores.append(min(100.0, round(recall * 100.0 + (15.0 if overlap >= 1 else 0.0), 1)))

        avg_score = round(sum(per_question_scores) / max(1, len(per_question_scores)), 1)
        high_risk = bool(verification_doc.get("high_risk"))
        match_score = float(match.get("overall_score", 0))

        # Safety Rule: Never independently authorize release of high-risk belongings
        if avg_score < 35.0:
            status = VerificationStatus.REJECTED.value
            flagged_reasons.append("Low answer consistency with protected report clues.")
        elif high_risk:
            status = VerificationStatus.MANUAL_REVIEW_REQUIRED.value
            flagged_reasons.append(
                "High-risk item policy: administrator manual approval is required before release."
            )
        elif avg_score >= 70.0 and match_score >= 65.0:
            status = VerificationStatus.PASSED.value
        elif avg_score >= 45.0:
            status = VerificationStatus.ADDITIONAL_INFO_REQUIRED.value
            flagged_reasons.append("Moderate consistency; additional details or admin review recommended.")
        else:
            status = VerificationStatus.MANUAL_REVIEW_REQUIRED.value

        return {
            "verification_score": avg_score,
            "verification_status": status,
            "flagged_reasons": list(dict.fromkeys(flagged_reasons)),
        }
