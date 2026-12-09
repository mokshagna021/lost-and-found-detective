import uuid
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status

from app.agents.base import utc_now_iso
from app.api.deps import get_current_user, redact_user
from app.core.rate_limit import limit_requests
from app.core.security import create_access_token, hash_password, verify_password
from app.db.base import DataStore
from app.db.repository import get_store
from app.models.schemas import (
    AccountStatus,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserRole,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, dependencies=[Depends(limit_requests("auth_register", 15, 60))])
def register(payload: RegisterRequest, store: DataStore = Depends(get_store)):
    role = payload.role.strip().lower()
    if role == UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator registration is disabled publicly.",
        )
    if role not in {UserRole.STUDENT.value, UserRole.FINDER.value}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Role must be 'student' or 'finder'.",
        )

    email = payload.email.lower().strip()
    if store.find_one("users", {"email": email}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user_id = f"USR-{uuid.uuid4().hex[:8].upper()}"
    user_doc = {
        "user_id": user_id,
        "name": payload.name.strip(),
        "email": email,
        "password_hash": hash_password(payload.password),
        "role": role,
        "account_status": AccountStatus.ACTIVE.value,
        "created_at": utc_now_iso(),
    }
    store.insert("users", user_id, user_doc)

    token = create_access_token(user_id=user_id, email=email, role=role)
    return TokenResponse(access_token=token, user=redact_user(user_doc))


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(limit_requests("auth_login", 25, 60))])
def login(payload: LoginRequest, store: DataStore = Depends(get_store)):
    email = payload.email.lower().strip()
    user = store.find_one("users", {"email": email})
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if user.get("account_status") == AccountStatus.SUSPENDED.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account has been suspended.")

    token = create_access_token(user_id=user["user_id"], email=user["email"], role=user["role"])
    return TokenResponse(access_token=token, user=redact_user(user))


@router.post("/forgot-password", dependencies=[Depends(limit_requests("auth_forgot", 10, 60))])
def forgot_password(payload: ForgotPasswordRequest, store: DataStore = Depends(get_store)):
    email = payload.email.lower().strip()
    user = store.find_one("users", {"email": email})
    if not user:
        return {
            "message": "If an account exists for that email, a password reset instruction has been generated.",
            "demo_reset_token": None,
        }
    token = uuid.uuid4().hex[:8].upper()
    expires = (datetime.now(timezone.utc) + timedelta(minutes=20)).isoformat()
    store.insert(
        "password_resets",
        email,
        {"email": email, "token": token, "expires_at": expires, "created_at": utc_now_iso()},
    )
    from app.core.config import get_settings

    is_dev = get_settings().APP_ENV.lower() != "production"
    return {
        "message": "Password reset instructions generated.",
        "demo_reset_token": token if is_dev else None,
    }


@router.post("/reset-password", dependencies=[Depends(limit_requests("auth_reset", 10, 60))])
def reset_password(payload: ResetPasswordRequest, store: DataStore = Depends(get_store)):
    email = payload.email.lower().strip()
    rec = store.get("password_resets", email)
    if not rec or rec.get("token") != payload.reset_token.strip().upper():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset token.")
    if rec.get("expires_at", "") < utc_now_iso():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired.")

    user = store.find_one("users", {"email": email})
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found.")

    store.update("users", user["user_id"], {"password_hash": hash_password(payload.new_password)})
    store.delete("password_resets", email)
    return {"message": "Password updated successfully. You may now sign in."}


@router.get("/me")
def get_me(user: dict = Depends(get_current_user)):
    return {"user": redact_user(user)}


@router.post("/logout")
def logout(user: dict = Depends(get_current_user)):
    return {"message": f"Session closed for {user['email']}."}
