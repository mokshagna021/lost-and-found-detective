from app.agents.description_analysis import DescriptionAnalysisAgent
from app.agents.duplicate_detection import DuplicateDetectionAgent
from app.agents.smart_matching import SmartMatchingAgent, confidence_band
from app.agents.vision_detective import VisionDetectiveAgent


def test_matching_wallet_scenario_scores_high():
    vision = VisionDetectiveAgent()
    desc = DescriptionAnalysisAgent()
    matcher = SmartMatchingAgent()

    lost = {
        "lost_item_id": "L1",
        "item_name": "Black Leather Wallet",
        "category": "Wallets and Purses",
        "description": "Black bifold leather wallet with tan stitching and brass corner clip",
        "brand": "Fossil",
        "colour": "Black",
        "distinguishing_features": "Tan stitching, brass corner clip",
        "lost_date": "2026-12-07",
        "lost_time": "14:00",
        "location": "Central Library",
    }
    found = {
        "found_item_id": "F1",
        "item_name": "Black Leather Billfold",
        "category": "Wallets and Purses",
        "description": "Found black leather billfold wallet with tan stitching and brass clip near print kiosk",
        "brand": "Fossil",
        "colour": "Black",
        "distinguishing_features": "Tan stitching, brass corner clip",
        "found_date": "2026-12-07",
        "found_time": "14:45",
        "location": "Central Library Study Hall",
    }

    res = matcher.compare(
        lost,
        found,
        vision.analyze(lost, []),
        vision.analyze(found, []),
        desc.analyze(lost),
        desc.analyze(found),
    )
    assert res["overall_score"] >= 80.0
    assert res["confidence_band"] == "High Confidence (80-100%)"
    assert len(res["reasoning"]) >= 5


def test_location_and_time_alone_never_create_strong_match():
    vision = VisionDetectiveAgent()
    desc = DescriptionAnalysisAgent()
    matcher = SmartMatchingAgent()

    lost = {
        "lost_item_id": "L2",
        "item_name": "Gold Ring",
        "category": "Jewellery",
        "description": "Thin engraved gold band",
        "brand": "Unknown",
        "colour": "Gold",
        "distinguishing_features": "Engraved inside",
        "lost_date": "2026-12-07",
        "lost_time": "14:00",
        "location": "Main Cafeteria",
    }
    found = {
        "found_item_id": "F2",
        "item_name": "Red Umbrella",
        "category": "Other",
        "description": "Large red folding umbrella with wooden handle",
        "brand": "Totes",
        "colour": "Red",
        "distinguishing_features": "Wooden curved handle",
        "found_date": "2026-12-07",
        "found_time": "14:15",
        "location": "Main Cafeteria",
    }

    res = matcher.compare(
        lost,
        found,
        vision.analyze(lost, []),
        vision.analyze(found, []),
        desc.analyze(lost),
        desc.analyze(found),
    )
    assert res["overall_score"] < 35.0
    assert confidence_band(res["overall_score"]) == "Low Confidence (<50%)"


def test_duplicate_detection_flags_without_deleting():
    dup = DuplicateDetectionAgent()
    vision = VisionDetectiveAgent()
    r1 = {
        "lost_item_id": "L-NEW",
        "user_id": "U1",
        "item_name": "Blue Hydro Flask Water Bottle",
        "category": "Accessories",
        "description": "Cobalt blue metal bottle with silver band left in cafeteria",
        "distinguishing_features": "Small dent near base",
        "location": "Main Cafeteria",
        "status": "REPORTED",
    }
    r2 = {
        "lost_item_id": "L-OLD",
        "user_id": "U1",
        "item_name": "Blue Hydro Flask Water Bottle",
        "category": "Accessories",
        "description": "Cobalt blue metal bottle with silver band left in cafeteria",
        "distinguishing_features": "Small dent near base",
        "location": "Main Cafeteria",
        "status": "REPORTED",
    }
    findings = dup.detect(r1, vision.analyze(r1, []), [r1, r2], {}, "lost_item_id")
    assert len(findings) == 1
    assert findings[0]["duplicate_report_id"] == "L-OLD"
    assert findings[0]["similarity_score"] >= 68.0
