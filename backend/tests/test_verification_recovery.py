from app.agents.ownership_verification import OwnershipVerificationAgent
from app.models.schemas import VerificationStatus


def test_high_risk_wallet_always_requires_manual_review():
    agent = OwnershipVerificationAgent()
    lost = {
        "lost_item_id": "L1",
        "item_name": "Black Wallet",
        "category": "Wallets and Purses",
        "colour": "Black",
        "distinguishing_features": "Tan stitching",
        "location": "Central Library",
        "lost_time": "14:00",
        "confidential_clues": "Metro transit pass and folded blue sticky note",
    }
    found = {
        "found_item_id": "F1",
        "item_name": "Black Wallet",
        "category": "Wallets and Purses",
        "colour": "Black",
        "distinguishing_features": "Tan stitching",
        "confidential_details": "Metro transit pass and blue sticky note inside sleeve",
    }
    match = {"match_id": "M1", "overall_score": 91.0}

    qs, enc_ans, high_risk = agent.generate_questions(lost, found, match)
    assert high_risk is True
    assert len(qs) >= 2
    # Must never expose confidential clue keywords literally inside encrypted string or leak answers
    assert "sticky note" not in " ".join(q["question"].lower() for q in qs)

    ver_doc = {
        "encrypted_or_protected_answers": enc_ans,
        "high_risk": high_risk,
    }
    responses = [
        {"question_id": q["question_id"], "answer": "Metro transit pass and folded blue sticky note inside tan stitching library 14:00"}
        for q in qs
    ]
    eval_res = agent.evaluate_responses(ver_doc, responses, match)
    # High-risk items must require manual admin approval before release
    assert eval_res["verification_status"] == VerificationStatus.MANUAL_REVIEW_REQUIRED.value
