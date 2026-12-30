from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.schemas.user import UserCreateRequest
from app.services.audit_service import record_audit_log


def list_users(db: Session, *, role: str | None = None) -> list[User]:
    stmt = select(User).order_by(User.created_at.desc())
    if role:
        stmt = stmt.where(User.role == role)
    return list(db.scalars(stmt).all())


def create_user(
    db: Session,
    *,
    data: UserCreateRequest,
    actor_user_id: int,
    ip_address: str | None = None,
) -> User:
    existing = db.scalar(select(User).where(User.username == data.username))
    if existing is not None:
        raise AppError(f"Username '{data.username}' is already taken.", status_code=409, code="USERNAME_EXISTS")

    user = User(
        username=data.username,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        role=data.role.value if isinstance(data.role, UserRole) else str(data.role),
        is_active=True,
    )
    db.add(user)
    try:
        db.flush()
        record_audit_log(
            db,
            actor_user_id=actor_user_id,
            action="USER_CREATED",
            entity_type="user",
            entity_id=user.id,
            details={"username": user.username, "role": user.role, "full_name": user.full_name},
            ip_address=ip_address,
        )
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError as exc:
        db.rollback()
        raise AppError("A user with that username already exists.", status_code=409, code="USERNAME_EXISTS") from exc


def update_user_status(
    db: Session,
    *,
    user_id: int,
    is_active: bool,
    actor: User,
    ip_address: str | None = None,
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise AppError("User not found.", status_code=404, code="USER_NOT_FOUND")
    if user.id == actor.id and not is_active:
        raise AppError("You cannot deactivate your own administrator account.", status_code=400, code="SELF_DEACTIVATE")

    old_status = user.is_active
    user.is_active = is_active
    record_audit_log(
        db,
        actor_user_id=actor.id,
        action="USER_STATUS_UPDATED",
        entity_type="user",
        entity_id=user.id,
        details={"username": user.username, "from": old_status, "to": is_active},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(user)
    return user


def reset_user_password(
    db: Session,
    *,
    user_id: int,
    new_password: str,
    actor: User,
    ip_address: str | None = None,
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise AppError("User not found.", status_code=404, code="USER_NOT_FOUND")

    user.password_hash = hash_password(new_password)
    record_audit_log(
        db,
        actor_user_id=actor.id,
        action="USER_PASSWORD_RESET",
        entity_type="user",
        entity_id=user.id,
        details={"username": user.username},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(user)
    return user
