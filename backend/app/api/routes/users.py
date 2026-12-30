from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, require_roles
from app.core.database import get_db
from app.models.user import User, UserRole
from app.schemas.user import (
    UserCreateRequest,
    UserPasswordResetRequest,
    UserResponse,
    UserStatusUpdateRequest,
)
from app.services import user_service

router = APIRouter(prefix="/users", tags=["User Management"])


@router.get("", response_model=list[UserResponse])
def get_users(
    role: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[UserResponse]:
    users = user_service.list_users(db, role=role)
    return [UserResponse.model_validate(u) for u in users]


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_staff_user(
    payload: UserCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> UserResponse:
    user = user_service.create_user(
        db,
        data=payload,
        actor_user_id=admin.id,
        ip_address=get_client_ip(request),
    )
    return UserResponse.model_validate(user)


@router.patch("/{user_id}/status", response_model=UserResponse)
def update_staff_status(
    user_id: int,
    payload: UserStatusUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> UserResponse:
    user = user_service.update_user_status(
        db,
        user_id=user_id,
        is_active=payload.is_active,
        actor=admin,
        ip_address=get_client_ip(request),
    )
    return UserResponse.model_validate(user)


@router.post("/{user_id}/reset-password", response_model=UserResponse)
def reset_staff_password(
    user_id: int,
    payload: UserPasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> UserResponse:
    user = user_service.reset_user_password(
        db,
        user_id=user_id,
        new_password=payload.new_password,
        actor=admin,
        ip_address=get_client_ip(request),
    )
    return UserResponse.model_validate(user)
