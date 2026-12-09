from typing import Any, Dict
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_access_token, redact_sensitive_text
from app.db.base import DataStore
from app.db.repository import get_store
from app.models.schemas import AccountStatus, UserRole


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    store: DataStore = Depends(get_store),
) -> Dict[str, Any]:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.")
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token.")

    user = store.get("users", user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account no longer exists.")
    if user.get("account_status") == AccountStatus.SUSPENDED.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is suspended. Contact an administrator.")
    return user


def require_roles(*allowed_roles: UserRole):
    allowed = {r.value for r in allowed_roles}

    def dependency(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        if user.get("role") not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role(s): {', '.join(sorted(allowed))}.",
            )
        return user

    return dependency


def redact_user(user: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "user_id": user["user_id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
        "created_at": user["created_at"],
        "account_status": user.get("account_status", AccountStatus.ACTIVE.value),
    }


def redact_lost_item(doc: Dict[str, Any], viewer: Dict[str, Any]) -> Dict[str, Any]:
    is_privileged = viewer.get("role") == UserRole.ADMIN.value or viewer.get("user_id") == doc.get("user_id")
    safe = dict(doc)
    safe.pop("confidential_clues", None)
    safe["description"] = redact_sensitive_text(safe.get("description", ""))
    safe["additional_info"] = redact_sensitive_text(safe.get("additional_info", ""))
    if not is_privileged:
        safe["user_id"] = "REDACTED"
        safe["contact_preference"] = "Protected (via Platform)"
    return safe


def redact_found_item(doc: Dict[str, Any], viewer: Dict[str, Any]) -> Dict[str, Any]:
    is_privileged = viewer.get("role") == UserRole.ADMIN.value or viewer.get("user_id") == doc.get("finder_id")
    safe = dict(doc)
    safe.pop("confidential_details", None)
    safe["description"] = redact_sensitive_text(safe.get("description", ""))
    safe["additional_notes"] = redact_sensitive_text(safe.get("additional_notes", ""))
    if not is_privileged:
        safe["finder_id"] = "REDACTED"
    return safe


def redact_verification(doc: Dict[str, Any]) -> Dict[str, Any]:
    safe = dict(doc)
    safe.pop("encrypted_or_protected_answers", None)
    return safe
