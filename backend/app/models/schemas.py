from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


class UserRole(str, Enum):
    STUDENT = "student"
    FINDER = "finder"
    ADMIN = "admin"


class AccountStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"


class ItemCategory(str, Enum):
    ELECTRONICS = "Electronics"
    IDENTITY_CARDS = "Identity Cards"
    WALLETS_AND_PURSES = "Wallets and Purses"
    BOOKS_AND_NOTEBOOKS = "Books and Notebooks"
    BAGS = "Bags"
    CLOTHING = "Clothing"
    JEWELLERY = "Jewellery"
    KEYS = "Keys"
    ACCESSORIES = "Accessories"
    OTHER = "Other"


class RecoveryStatus(str, Enum):
    REPORTED = "REPORTED"
    MATCH_FOUND = "MATCH FOUND"
    VERIFICATION_PENDING = "VERIFICATION PENDING"
    VERIFIED = "VERIFIED"
    HANDOVER_SCHEDULED = "HANDOVER SCHEDULED"
    RECOVERED = "RECOVERED"
    NO_MATCH_FOUND = "NO_MATCH_FOUND"
    REJECTED_MATCH = "REJECTED_MATCH"
    DISPUTED = "DISPUTED"
    EXPIRED = "EXPIRED"


class MatchStatus(str, Enum):
    PENDING = "pending"
    SAVED = "saved"
    REJECTED = "rejected"
    VERIFICATION_REQUESTED = "verification_requested"
    VERIFIED = "verified"
    SUSPICIOUS = "suspicious"
    DISPUTED = "disputed"


class VerificationStatus(str, Enum):
    PENDING = "Verification Pending"
    ADDITIONAL_INFO_REQUIRED = "Additional Information Required"
    PASSED = "Verification Passed"
    MANUAL_REVIEW_REQUIRED = "Manual Review Required"
    REJECTED = "Verification Rejected"


class NotificationType(str, Enum):
    NEW_MATCH = "New potential match"
    MATCH_UPDATED = "Match confidence updated"
    VERIFICATION_REQUEST = "Verification request"
    VERIFICATION_RESULT = "Verification result"
    FINDER_RESPONSE = "Finder response"
    HANDOVER_SCHEDULED = "Handover scheduled"
    ITEM_RECOVERED = "Item successfully recovered"


# ---------------- Auth & Users ----------------

class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(..., description="Only 'student' or 'finder' allowed publicly")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    reset_token: str = Field(..., min_length=6)
    new_password: str = Field(..., min_length=6, max_length=128)


class UserPublic(BaseModel):
    user_id: str
    name: str
    email: EmailStr
    role: UserRole
    created_at: str
    account_status: AccountStatus = AccountStatus.ACTIVE


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class UserStatusUpdate(BaseModel):
    account_status: AccountStatus
    role: Optional[UserRole] = None


# ---------------- Reports ----------------

class LostItemCreate(BaseModel):
    item_name: str = Field(..., min_length=2, max_length=150)
    category: ItemCategory
    description: str = Field(..., min_length=5, max_length=2500)
    brand: str = Field(default="Unknown", max_length=100)
    colour: str = Field(..., min_length=2, max_length=60)
    distinguishing_features: str = Field(..., min_length=2, max_length=1000)
    lost_date: str = Field(..., min_length=4, max_length=30)
    lost_time: str = Field(..., min_length=2, max_length=30)
    location: str = Field(..., min_length=2, max_length=200)
    additional_info: str = Field(default="", max_length=1500)
    contact_preference: str = Field(default="In-App Platform Messaging", max_length=100)
    confidential_clues: str = Field(
        default="",
        max_length=1000,
        description="Private ownership verification details never shown publicly",
    )
    image_urls: List[str] = Field(default_factory=list, max_length=5)

    @field_validator("image_urls")
    @classmethod
    def validate_safe_image_urls(cls, urls: List[str]) -> List[str]:
        for u in urls:
            if not (u.startswith("/api/uploads/") or u.startswith("https://")):
                raise ValueError("Image URLs must use '/api/uploads/' or 'https://'.")
        return urls


class LostItemUpdate(BaseModel):
    item_name: Optional[str] = None
    description: Optional[str] = None
    brand: Optional[str] = None
    colour: Optional[str] = None
    distinguishing_features: Optional[str] = None
    location: Optional[str] = None
    additional_info: Optional[str] = None
    status: Optional[str] = None


class FoundItemCreate(BaseModel):
    item_name: str = Field(..., min_length=2, max_length=150)
    category: ItemCategory
    description: str = Field(..., min_length=5, max_length=2500)
    colour: str = Field(..., min_length=2, max_length=60)
    brand: str = Field(default="Not Visible", max_length=100)
    distinguishing_features: str = Field(..., min_length=2, max_length=1000)
    found_date: str = Field(..., min_length=4, max_length=30)
    found_time: str = Field(..., min_length=2, max_length=30)
    location: str = Field(..., min_length=2, max_length=200)
    safe_handover_location: str = Field(default="Campus Security Desk", max_length=200)
    additional_notes: str = Field(default="", max_length=1500)
    confidential_details: str = Field(
        default="",
        max_length=1000,
        description="Private details observed by finder used only by Verification Agent",
    )
    image_urls: List[str] = Field(default_factory=list, max_length=5)

    @field_validator("image_urls")
    @classmethod
    def validate_safe_found_image_urls(cls, urls: List[str]) -> List[str]:
        for u in urls:
            if not (u.startswith("/api/uploads/") or u.startswith("https://")):
                raise ValueError("Image URLs must use '/api/uploads/' or 'https://'.")
        return urls


class FoundItemUpdate(BaseModel):
    item_name: Optional[str] = None
    description: Optional[str] = None
    safe_handover_location: Optional[str] = None
    additional_notes: Optional[str] = None
    status: Optional[str] = None


# ---------------- AI & Investigation ----------------

class VisionAnalysisResult(BaseModel):
    primary_object: str
    predicted_category: str
    visible_colours: List[str]
    identified_brand: str
    visual_characteristics: List[str]
    distinguishing_features: List[str]
    structured_visual_description: str
    confidence_note: str
    ai_mode: str = "demo_heuristic"


class DescriptionAnalysisResult(BaseModel):
    keywords: List[str]
    item_characteristics: List[str]
    synonyms: List[str]
    normalized_summary: str
    conflicting_claims: List[str]
    semantic_tokens: List[str]
    ai_mode: str = "demo_heuristic"


class MatchActionRequest(BaseModel):
    action: str = Field(..., pattern="^(save|reject|request_verification|report_suspicious)$")
    reason: Optional[str] = None


class VerificationAnswerItem(BaseModel):
    question_id: str
    answer: str = Field(..., min_length=1, max_length=500)


class VerificationSubmitRequest(BaseModel):
    responses: List[VerificationAnswerItem]


class AdminVerificationDecision(BaseModel):
    decision: VerificationStatus
    notes: str = Field(default="", max_length=1000)


class HandoverScheduleRequest(BaseModel):
    match_id: str
    handover_location: str = Field(..., min_length=2, max_length=200)
    proposed_time: str = Field(..., min_length=3, max_length=100)
    notes: str = Field(default="", max_length=500)


class HandoverConfirmRequest(BaseModel):
    confirmed: bool = True
    notes: str = Field(default="", max_length=500)


class DisputeCreateRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=1000)


class DisputeResolveRequest(BaseModel):
    resolution: str = Field(..., min_length=5, max_length=1000)
    new_recovery_status: RecoveryStatus


class ReportContentFlagRequest(BaseModel):
    report_type: str = Field(..., pattern="^(lost|found|match)$")
    report_id: str
    reason: str = Field(..., min_length=5, max_length=1000)


class AdminModerationRequest(BaseModel):
    action: str = Field(..., pattern="^(dismiss|flag_suspicious|close_report|merge_duplicate)$")
    notes: str = Field(default="", max_length=1000)


class MatchingWeightsUpdate(BaseModel):
    visual_similarity: float = Field(..., ge=0, le=100)
    description_similarity: float = Field(..., ge=0, le=100)
    distinguishing_features: float = Field(..., ge=0, le=100)
    location_compatibility: float = Field(..., ge=0, le=100)
    time_compatibility: float = Field(..., ge=0, le=100)
    category_compatibility: float = Field(..., ge=0, le=100)

