from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import create_access_token, verify_password
from app.models.user import User
from app.schemas.auth import TokenResponse
from app.schemas.user import UserResponse
from app.services.audit_service import record_audit_log


def authenticate_user(
    db: Session,
    *,
    username: str,
    password: str,
    ip_address: str | None = None,
) -> TokenResponse:
    normalized = username.strip().lower()
    user = db.scalar(select(User).where(User.username == normalized))

    if user is None or not verify_password(password, user.password_hash):
        record_audit_log(
            db,
            actor_user_id=user.id if user else None,
            action="LOGIN_FAILED",
            entity_type="user",
            entity_id=user.id if user else normalized,
            details={"username": normalized, "reason": "invalid_credentials"},
            ip_address=ip_address,
            commit=True,
        )
        raise AppError("Invalid username or password.", status_code=401, code="INVALID_CREDENTIALS")

    if not user.is_active:
        record_audit_log(
            db,
            actor_user_id=user.id,
            action="LOGIN_BLOCKED",
            entity_type="user",
            entity_id=user.id,
            details={"username": normalized, "reason": "account_inactive"},
            ip_address=ip_address,
            commit=True,
        )
        raise AppError(
            "This account has been deactivated. Contact the administrator.",
            status_code=403,
            code="ACCOUNT_INACTIVE",
        )

    token, expires_in = create_access_token(subject=str(user.id), role=user.role)
    record_audit_log(
        db,
        actor_user_id=user.id,
        action="LOGIN_SUCCESS",
        entity_type="user",
        entity_id=user.id,
        details={"username": user.username, "role": user.role},
        ip_address=ip_address,
        commit=True,
    )

    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )
