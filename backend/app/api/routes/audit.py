from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.audit_log import AuditLog
from app.models.user import User, UserRole
from app.schemas.analytics import AuditLogItem, AuditLogListResponse

router = APIRouter(prefix="/audit", tags=["Audit Logs"])


@router.get("", response_model=AuditLogListResponse)
def get_audit_logs(
    action: str | None = Query(default=None, max_length=64),
    entity_type: str | None = Query(default=None, max_length=64),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=40, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> AuditLogListResponse:
    stmt = (
        select(AuditLog)
        .options(joinedload(AuditLog.actor))
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    )
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if entity_type:
        stmt = stmt.where(AuditLog.entity_type == entity_type)

    rows = list(db.scalars(stmt).all())
    total = len(rows)
    start = max(0, (page - 1) * page_size)
    page_items = rows[start : start + page_size]

    return AuditLogListResponse(
        items=[
            AuditLogItem(
                id=row.id,
                actor_user_id=row.actor_user_id,
                actor_username=row.actor.username if row.actor else "system",
                action=row.action,
                entity_type=row.entity_type,
                entity_id=row.entity_id,
                details=row.details or {},
                ip_address=row.ip_address,
                created_at=row.created_at,
            )
            for row in page_items
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.delete("/{log_id}")
def delete_audit_log(
    log_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, object]:
    row = db.get(AuditLog, log_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit log not found.")
    db.delete(row)
    db.commit()
    return {"deleted": True, "log_id": log_id}


@router.delete("")
def delete_all_audit_logs(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, object]:
    result = db.execute(delete(AuditLog))
    deleted_count = int(result.rowcount or 0)
    db.commit()
    return {"deleted": True, "deleted_count": deleted_count}
