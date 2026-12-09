from pathlib import Path
from typing import Tuple
from PIL import Image, ImageDraw

from app.agents.orchestrator import orchestrator
from app.core.config import get_settings
from app.core.security import encrypt_confidential_data, hash_password
from app.db.base import DataStore


def _draw_demo_image(path: Path, bg: Tuple[int, int, int], shape_fn) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (420, 300), bg)
    draw = ImageDraw.Draw(img)
    shape_fn(draw)
    img.save(path, format="PNG")
    return path.read_bytes()


def _create_demo_photos(upload_root: Path) -> dict:
    demo_dir = upload_root / "demo"
    photos = {}

    # 1. Black wallet (lost & found versions with subtle lighting shift)
    photos["wallet_lost"] = _draw_demo_image(
        demo_dir / "wallet_lost.png",
        (235, 239, 245),
        lambda d: (
            d.rounded_rectangle([85, 65, 335, 235], radius=18, fill=(24, 24, 30), outline=(65, 70, 82), width=4),
            d.line([95, 195, 325, 195], fill=(175, 145, 85), width=2),
            d.rectangle([255, 88, 315, 112], fill=(55, 62, 75)),
        ),
    )
    photos["wallet_found"] = _draw_demo_image(
        demo_dir / "wallet_found.png",
        (225, 230, 238),
        lambda d: (
            d.rounded_rectangle([90, 70, 330, 230], radius=18, fill=(20, 22, 28), outline=(72, 76, 88), width=4),
            d.line([100, 192, 320, 192], fill=(178, 148, 88), width=2),
            d.rectangle([252, 92, 312, 114], fill=(58, 65, 78)),
        ),
    )

    # 2. Blue water bottle vs Sports area teal/blue bottle
    photos["bottle_lost"] = _draw_demo_image(
        demo_dir / "bottle_lost.png",
        (240, 244, 250),
        lambda d: (
            d.rounded_rectangle([165, 70, 255, 260], radius=20, fill=(35, 105, 215), outline=(20, 60, 140), width=3),
            d.rectangle([182, 42, 238, 72], fill=(30, 35, 45)),
            d.rectangle([165, 150, 255, 185], fill=(210, 225, 245)),
        ),
    )
    photos["bottle_found"] = _draw_demo_image(
        demo_dir / "bottle_found.png",
        (228, 238, 242),
        lambda d: (
            d.rounded_rectangle([162, 74, 258, 258], radius=22, fill=(20, 145, 175), outline=(15, 95, 115), width=3),
            d.rectangle([184, 46, 236, 74], fill=(195, 200, 205)),
        ),
    )

    # 3. Laptop bag with distinctive cyan-gold hexagonal sticker
    def _draw_bag(d, offset_x=0):
        d.rounded_rectangle([70 + offset_x, 60, 350 + offset_x, 245], radius=16, fill=(48, 55, 68), outline=(25, 30, 40), width=4)
        d.line([70 + offset_x, 120, 350 + offset_x, 120], fill=(90, 102, 120), width=3)
        # Distinctive hexagonal sticker
        d.polygon(
            [(270 + offset_x, 150), (295 + offset_x, 162), (295 + offset_x, 188), (270 + offset_x, 200), (245 + offset_x, 188), (245 + offset_x, 162)],
            fill=(6, 182, 212),
            outline=(245, 158, 11),
        )

    photos["bag_lost"] = _draw_demo_image(demo_dir / "bag_lost.png", (238, 242, 248), lambda d: _draw_bag(d, 0))
    photos["bag_found"] = _draw_demo_image(demo_dir / "bag_found.png", (232, 236, 244), lambda d: _draw_bag(d, 4))

    # 4. Redacted Identity Card holder
    photos["id_card"] = _draw_demo_image(
        demo_dir / "id_card.png",
        (242, 245, 250),
        lambda d: (
            d.rounded_rectangle([95, 80, 325, 225], radius=12, fill=(23, 37, 84), outline=(59, 130, 246), width=3),
            d.rectangle([115, 105, 170, 165], fill=(148, 163, 184)),
            d.rectangle([185, 112, 300, 126], fill=(226, 232, 240)),
            d.rectangle([185, 140, 275, 152], fill=(148, 163, 184)),
        ),
    )

    # 5. Recovered Silver Headphones
    photos["headphones"] = _draw_demo_image(
        demo_dir / "headphones.png",
        (236, 240, 246),
        lambda d: (
            d.arc([120, 50, 300, 230], start=180, end=360, fill=(55, 65, 81), width=14),
            d.ellipse([105, 135, 155, 205], fill=(192, 198, 208), outline=(30, 41, 59), width=4),
            d.ellipse([265, 135, 315, 205], fill=(192, 198, 208), outline=(30, 41, 59), width=4),
        ),
    )
    return photos


def seed_demo_data(store: DataStore) -> None:
    """Populate realistic hackathon demo users and all 4 required scenarios if not already seeded."""
    if store.get("users", "USR-DEMO-STUDENT") and store.get("recoveries", "REC-DEMO-01"):
        return

    settings = get_settings()
    photos = _create_demo_photos(Path(settings.LOCAL_UPLOAD_DIR))

    # Seed Demo Users (never use real personal data)
    users = [
        {
            "user_id": "USR-DEMO-STUDENT",
            "name": "Aarav Sharma (Demo Student)",
            "email": "student@campus.demo",
            "password_hash": hash_password("Detective123!"),
            "role": "student",
            "account_status": "active",
            "created_at": "2026-12-01T09:00:00+00:00",
        },
        {
            "user_id": "USR-DEMO-STUDENT2",
            "name": "Maya Patel (Demo Student 2)",
            "email": "maya@campus.demo",
            "password_hash": hash_password("Detective123!"),
            "role": "student",
            "account_status": "active",
            "created_at": "2026-12-01T10:00:00+00:00",
        },
        {
            "user_id": "USR-DEMO-FINDER",
            "name": "Jordan Lee (Demo Finder)",
            "email": "finder@campus.demo",
            "password_hash": hash_password("Detective123!"),
            "role": "finder",
            "account_status": "active",
            "created_at": "2026-12-01T09:15:00+00:00",
        },
        {
            "user_id": "USR-DEMO-ADMIN",
            "name": "Chief Inspector Admin",
            "email": "admin@campus.demo",
            "password_hash": hash_password("AdminDetective123!"),
            "role": "admin",
            "account_status": "active",
            "created_at": "2026-12-01T08:00:00+00:00",
        },
    ]
    for u in users:
        store.insert("users", u["user_id"], u)

    # Seed Lost Items
    lost_items = [
        {
            "lost_item_id": "LST-DEMO-01",
            "user_id": "USR-DEMO-STUDENT",
            "item_name": "Black Leather Bifold Wallet",
            "category": "Wallets and Purses",
            "description": "Slim black leather bifold wallet with tan stitching along the lower edge and a subtle brass corner clasp.",
            "brand": "Fossil",
            "colour": "Black",
            "distinguishing_features": "Tan bottom stitching, brass corner clip, faint coffee stain inside card slot",
            "image_urls": ["/api/uploads/demo/wallet_lost.png"],
            "lost_date": "2026-12-07",
            "lost_time": "14:30",
            "location": "Central Library — 2nd Floor Quiet Zone",
            "additional_info": "Last used at library print kiosk before heading to lecture.",
            "contact_preference": "In-App Platform Messaging",
            "confidential_clues": "Contains metro transit pass, library receipt, and folded blue sticky note inside inner sleeve",
            "status": "REPORTED",
            "is_demo": True,
            "created_at": "2026-12-07T15:00:00+00:00",
        },
        {
            "lost_item_id": "LST-DEMO-02",
            "user_id": "USR-DEMO-STUDENT",
            "item_name": "Insulated Blue Water Bottle",
            "category": "Accessories",
            "description": "Matte cobalt blue stainless steel water bottle with black screw cap and silver grip band.",
            "brand": "Hydro Flask",
            "colour": "Blue",
            "distinguishing_features": "Small dent near base, silver center band",
            "image_urls": ["/api/uploads/demo/bottle_lost.png"],
            "lost_date": "2026-12-06",
            "lost_time": "12:15",
            "location": "Main Campus Cafeteria",
            "additional_info": "Left on corner table near beverage counter.",
            "contact_preference": "In-App Platform Messaging",
            "confidential_clues": "Bottom base has initials A.S. in silver marker",
            "status": "REPORTED",
            "is_demo": True,
            "created_at": "2026-12-06T13:00:00+00:00",
        },
        {
            "lost_item_id": "LST-DEMO-03",
            "user_id": "USR-DEMO-STUDENT",
            "item_name": "Charcoal Laptop Bag with Hexagonal Sticker",
            "category": "Bags",
            "description": "15-inch padded charcoal grey laptop messenger bag with front zipper pocket and reflective stripe.",
            "brand": "SwissGear",
            "colour": "Grey",
            "distinguishing_features": "Hexagonal cyan-and-amber robotics sticker on bottom-right front flap",
            "image_urls": ["/api/uploads/demo/bag_lost.png"],
            "lost_date": "2026-12-08",
            "lost_time": "10:00",
            "location": "Engineering Block — Room E-204",
            "additional_info": "Contains study notebook and USB-C hub.",
            "contact_preference": "In-App Platform Messaging",
            "confidential_clues": "2 spiral notebooks inside, orange lanyard clipped to inner mesh pocket",
            "status": "REPORTED",
            "is_demo": True,
            "created_at": "2026-12-08T10:45:00+00:00",
        },
        {
            "lost_item_id": "LST-DEMO-04",
            "user_id": "USR-DEMO-STUDENT",
            "item_name": "Campus Student Identity Card in Navy Sleeve",
            "category": "Identity Cards",
            "description": "Standard university smart ID card in a navy plastic sleeve.",
            "brand": "CampusPass",
            "colour": "Navy Blue",
            "distinguishing_features": "Navy plastic sleeve, blue border",
            "image_urls": ["/api/uploads/demo/id_card.png"],
            "lost_date": "2026-12-07",
            "lost_time": "16:20",
            "location": "Student Union Atrium",
            "additional_info": "Dropped near main staircase.",
            "contact_preference": "In-App Platform Messaging",
            "confidential_clues": "Small holographic library barcode sticker on reverse side",
            "status": "REPORTED",
            "is_demo": True,
            "created_at": "2026-12-07T17:00:00+00:00",
        },
        {
            "lost_item_id": "LST-DEMO-05",
            "user_id": "USR-DEMO-STUDENT2",
            "item_name": "University ID Card (Navy Holder)",
            "category": "Identity Cards",
            "description": "Student campus identity badge inside a navy blue protector sleeve.",
            "brand": "CampusPass",
            "colour": "Navy Blue",
            "distinguishing_features": "Navy sleeve, blue border",
            "image_urls": ["/api/uploads/demo/id_card.png"],
            "lost_date": "2026-12-07",
            "lost_time": "16:45",
            "location": "Student Union Cafe",
            "additional_info": "Lost around late afternoon.",
            "contact_preference": "In-App Platform Messaging",
            "confidential_clues": "No stickers, clear back window",
            "status": "REPORTED",
            "is_demo": True,
            "created_at": "2026-12-07T17:25:00+00:00",
        },
        {
            "lost_item_id": "LST-DEMO-06",
            "user_id": "USR-DEMO-STUDENT",
            "item_name": "Silver Wireless Over-Ear Headphones",
            "category": "Electronics",
            "description": "Foldable silver over-ear Bluetooth headphones with dark charcoal headband.",
            "brand": "Sony",
            "colour": "Silver",
            "distinguishing_features": "Light scuff on left earcup, braided AUX cable in pouch",
            "image_urls": ["/api/uploads/demo/headphones.png"],
            "lost_date": "2026-12-03",
            "lost_time": "11:00",
            "location": "Central Library Reading Room",
            "additional_info": "Left at desk 14.",
            "contact_preference": "In-App Platform Messaging",
            "confidential_clues": "Right earcup cushion has tiny pinpoint nick",
            "status": "RECOVERED",
            "is_demo": True,
            "created_at": "2026-12-03T12:00:00+00:00",
        },
    ]

    found_items = [
        {
            "found_item_id": "FND-DEMO-01",
            "finder_id": "USR-DEMO-FINDER",
            "item_name": "Black Leather Wallet",
            "category": "Wallets and Purses",
            "description": "Found a black bifold leather wallet with tan bottom seam under study carrel near print station.",
            "colour": "Black",
            "brand": "Fossil",
            "distinguishing_features": "Tan bottom stitching, brass corner clip",
            "image_urls": ["/api/uploads/demo/wallet_found.png"],
            "found_date": "2026-12-07",
            "found_time": "15:10",
            "location": "Central Library — Study Hall Print Kiosk",
            "safe_handover_location": "Central Library Information Counter",
            "additional_notes": "Kept sealed; no card details photographed or listed.",
            "confidential_details": "Metro transit pass and folded blue sticky note visible inside sleeve",
            "status": "REPORTED",
            "is_demo": True,
            "created_at": "2026-12-07T15:20:00+00:00",
        },
        {
            "found_item_id": "FND-DEMO-02",
            "finder_id": "USR-DEMO-FINDER",
            "item_name": "Teal/Blue Metal Water Bottle",
            "category": "Accessories",
            "description": "Teal-blue metal insulated flask with silver cap found beside bleachers.",
            "colour": "Cyan",
            "brand": "Not Visible",
            "distinguishing_features": "Silver screw cap, minor surface scuff",
            "image_urls": ["/api/uploads/demo/bottle_found.png"],
            "found_date": "2026-12-06",
            "found_time": "17:40",
            "location": "Sports Complex — Outdoor Track Bleachers",
            "safe_handover_location": "Campus Security Desk (Main Gate)",
            "additional_notes": "Turned in after evening track session.",
            "confidential_details": "Blank underside, no initials",
            "status": "REPORTED",
            "is_demo": True,
            "created_at": "2026-12-06T18:00:00+00:00",
        },
        {
            "found_item_id": "FND-DEMO-03",
            "finder_id": "USR-DEMO-FINDER",
            "item_name": "Grey Laptop Bag with Cyan-Gold Hexagon Sticker",
            "category": "Bags",
            "description": "Charcoal grey laptop messenger bag left beside podium in Engineering Hall.",
            "colour": "Grey",
            "brand": "SwissGear",
            "distinguishing_features": "Hexagonal cyan and gold sticker on front pocket",
            "image_urls": ["/api/uploads/demo/bag_found.png"],
            "found_date": "2026-12-08",
            "found_time": "11:15",
            "location": "Engineering Block — Room E-204",
            "safe_handover_location": "Campus Security Desk (Main Gate)",
            "additional_notes": "Bag zipped shut; handed to department desk.",
            "confidential_details": "2 notebooks and orange lanyard inside inner mesh pocket",
            "status": "REPORTED",
            "is_demo": True,
            "created_at": "2026-12-08T11:30:00+00:00",
        },
        {
            "found_item_id": "FND-DEMO-04",
            "finder_id": "USR-DEMO-FINDER",
            "item_name": "Student ID Card in Navy Sleeve",
            "category": "Identity Cards",
            "description": "Found a campus ID badge in a navy sleeve near Student Union steps. Card number hidden for privacy.",
            "colour": "Navy Blue",
            "brand": "CampusPass",
            "distinguishing_features": "Navy sleeve, blue border",
            "image_urls": ["/api/uploads/demo/id_card.png"],
            "found_date": "2026-12-07",
            "found_time": "17:05",
            "location": "Student Union Atrium",
            "safe_handover_location": "Student Union Reception Desk",
            "additional_notes": "Sensitive numbers intentionally omitted.",
            "confidential_details": "Holographic library sticker on back of sleeve",
            "status": "REPORTED",
            "is_demo": True,
            "created_at": "2026-12-07T17:15:00+00:00",
        },
        {
            "found_item_id": "FND-DEMO-05",
            "finder_id": "USR-DEMO-FINDER",
            "item_name": "Silver Sony Wireless Headphones",
            "category": "Electronics",
            "description": "Silver over-ear Bluetooth headphones found on reading desk 14.",
            "colour": "Silver",
            "brand": "Sony",
            "distinguishing_features": "Light scuff on left earcup",
            "image_urls": ["/api/uploads/demo/headphones.png"],
            "found_date": "2026-12-03",
            "found_time": "11:40",
            "location": "Central Library Reading Room",
            "safe_handover_location": "Central Library Information Counter",
            "additional_notes": "Returned safely.",
            "confidential_details": "Pinpoint nick on right earpad",
            "status": "RECOVERED",
            "is_demo": True,
            "created_at": "2026-12-03T12:10:00+00:00",
        },
    ]

    photo_map = {
        "LST-DEMO-01": [photos["wallet_lost"]],
        "LST-DEMO-02": [photos["bottle_lost"]],
        "LST-DEMO-03": [photos["bag_lost"]],
        "LST-DEMO-04": [photos["id_card"]],
        "LST-DEMO-05": [photos["id_card"]],
        "LST-DEMO-06": [photos["headphones"]],
        "FND-DEMO-01": [photos["wallet_found"]],
        "FND-DEMO-02": [photos["bottle_found"]],
        "FND-DEMO-03": [photos["bag_found"]],
        "FND-DEMO-04": [photos["id_card"]],
        "FND-DEMO-05": [photos["headphones"]],
    }

    for l_item in lost_items:
        store.insert("lost_items", l_item["lost_item_id"], l_item)
    for f_item in found_items:
        store.insert("found_items", f_item["found_item_id"], f_item)

    # Run orchestrator on demo pairs so all investigations, matches, logs, and notifications are authentic
    for l_item in lost_items:
        if l_item["status"] != "RECOVERED":
            orchestrator.investigate_report(store, "lost", l_item, photo_map[l_item["lost_item_id"]])
    for f_item in found_items:
        if f_item["status"] != "RECOVERED":
            orchestrator.investigate_report(store, "found", f_item, photo_map[f_item["found_item_id"]])

    # Seed Scenario 4 manual review verification record for competing Identity Card claims
    id_match = store.find_one("matches", {"lost_item_id": "LST-DEMO-04", "found_item_id": "FND-DEMO-04"})
    if id_match:
        ver_id = "VER-DEMO-ID04"
        store.insert(
            "verifications",
            ver_id,
            {
                "verification_id": ver_id,
                "match_id": id_match["match_id"],
                "lost_item_id": "LST-DEMO-04",
                "found_item_id": "FND-DEMO-04",
                "claimant_id": "USR-DEMO-STUDENT",
                "questions": [
                    {
                        "question_id": "q_demo_1",
                        "question": "What sticker or barcode (if any) is placed on the reverse side of your card sleeve?",
                    },
                    {
                        "question_id": "q_demo_2",
                        "question": "Which exact campus building wing did you last use the card in before losing it?",
                    },
                ],
                "encrypted_or_protected_answers": encrypt_confidential_data(
                    [
                        {"question_id": "q_demo_1", "expected": "holographic library barcode sticker"},
                        {"question_id": "q_demo_2", "expected": "Student Union Atrium"},
                    ]
                ),
                "claimant_responses": [
                    {"question_id": "q_demo_1", "answer": "Not completely sure, maybe a barcode"},
                    {"question_id": "q_demo_2", "answer": "Student Union"},
                ],
                "verification_score": 52.0,
                "verification_status": "Manual Review Required",
                "high_risk": True,
                "flagged_reasons": [
                    "Multiple competing Identity Card reports (LST-DEMO-04 & LST-DEMO-05) detected.",
                    "High-risk item policy: administrator manual approval is required before release.",
                ],
                "reviewed_by": None,
                "reviewer_notes": "",
                "created_at": "2026-12-07T18:00:00+00:00",
            },
        )

    # Seed 1 completed recovery (Headphones) so analytics & Recovery Tracking showcase all 6 workflow stages
    store.insert(
        "matches",
        "MTH-DEMO-REC1",
        {
            "match_id": "MTH-DEMO-REC1",
            "lost_item_id": "LST-DEMO-06",
            "found_item_id": "FND-DEMO-05",
            "visual_similarity": 94.0,
            "description_similarity": 91.5,
            "distinguishing_feature_score": 88.0,
            "location_score": 98.0,
            "time_score": 96.0,
            "category_score": 100.0,
            "overall_score": 93.1,
            "confidence_band": "High Confidence (80-100%)",
            "reasoning": [
                "Strong visual & brand match: Silver Sony over-ear headphones.",
                "Left earcup scuff matches across both reports.",
                "Found within 40 minutes at Central Library Reading Room.",
            ],
            "ai_mode": "demo_heuristic",
            "status": "verified",
            "created_at": "2026-12-03T12:20:00+00:00",
        },
    )
    store.insert(
        "recoveries",
        "REC-DEMO-01",
        {
            "recovery_id": "REC-DEMO-01",
            "match_id": "MTH-DEMO-REC1",
            "lost_item_id": "LST-DEMO-06",
            "found_item_id": "FND-DEMO-05",
            "handover_location": "Central Library Information Counter",
            "proposed_time": "2026-12-03 16:00",
            "notes": "Verified at desk and handed over cleanly.",
            "owner_confirmation": True,
            "finder_confirmation": True,
            "admin_approved": True,
            "recovery_status": "RECOVERED",
            "dispute_reason": "",
            "resolution_notes": "",
            "created_at": "2026-12-03T13:00:00+00:00",
            "completed_at": "2026-12-03T16:15:00+00:00",
        },
    )
