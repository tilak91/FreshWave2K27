from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, require_roles
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import rate_limiter
from app.models.user import User, UserRole
from app.schemas.entry import (
    EntryLogListResponse,
    ManualConfirmRequest,
    ManualLookupRequest,
    QRVerifyRequest,
)
from app.services import entry_service

router = APIRouter(prefix="/entry", tags=["Entry Verification"])


@router.post("/qr/verify")
def verify_qr(
    payload: QRVerifyRequest,
    request: Request,
    db: Session = Depends(get_db),
    staff: User = Depends(require_roles(UserRole.GATE_STAFF)),
) -> JSONResponse:
    ip = get_client_ip(request) or "unknown"
    allowed, retry_after = rate_limiter.check(
        f"qr_verify:{staff.id}:{ip}",
        max_requests=settings.RATE_LIMIT_VERIFY_MAX,
        window_seconds=settings.RATE_LIMIT_VERIFY_WINDOW_SECONDS,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Scan rate limit exceeded. Please pause briefly.",
            headers={"Retry-After": str(retry_after)},
        )

    http_code, body = entry_service.verify_qr_entry(
        db,
        raw_qr_token=payload.qr_token,
        staff=staff,
        ip_address=ip,
    )
    return JSONResponse(status_code=http_code, content=body.model_dump(mode="json"))


@router.post("/manual/lookup")
def manual_lookup(
    payload: ManualLookupRequest,
    request: Request,
    db: Session = Depends(get_db),
    staff: User = Depends(require_roles(UserRole.GATE_STAFF)),
) -> JSONResponse:
    ip = get_client_ip(request) or "unknown"
    allowed, retry_after = rate_limiter.check(
        f"manual_lookup:{staff.id}:{ip}",
        max_requests=settings.RATE_LIMIT_MANUAL_LOOKUP_MAX,
        window_seconds=settings.RATE_LIMIT_MANUAL_LOOKUP_WINDOW_SECONDS,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Manual lookup rate limit exceeded. Wait a moment before retrying.",
            headers={"Retry-After": str(retry_after)},
        )

    http_code, body = entry_service.manual_lookup_by_roll(
        db,
        roll_number=payload.roll_number,
        staff=staff,
    )
    return JSONResponse(status_code=http_code, content=body.model_dump(mode="json"))


@router.post("/manual/confirm")
def manual_confirm(
    payload: ManualConfirmRequest,
    request: Request,
    db: Session = Depends(get_db),
    staff: User = Depends(require_roles(UserRole.GATE_STAFF)),
) -> JSONResponse:
    ip = get_client_ip(request) or "unknown"
    allowed, retry_after = rate_limiter.check(
        f"manual_confirm:{staff.id}:{ip}",
        max_requests=settings.RATE_LIMIT_VERIFY_MAX,
        window_seconds=settings.RATE_LIMIT_VERIFY_WINDOW_SECONDS,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Verification rate limit exceeded. Wait a moment before retrying.",
            headers={"Retry-After": str(retry_after)},
        )

    http_code, body = entry_service.confirm_manual_entry(
        db,
        roll_number=payload.roll_number,
        id_card_confirmed=payload.id_card_confirmed,
        staff=staff,
        ip_address=ip,
    )
    return JSONResponse(status_code=http_code, content=body.model_dump(mode="json"))


@router.get("/logs", response_model=EntryLogListResponse)
def get_entry_logs(
    verification_method: str | None = Query(default=None, max_length=32),
    result: str | None = Query(default=None, max_length=32),
    search: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=200),
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(UserRole.ADMIN, UserRole.GATE_STAFF)),
) -> EntryLogListResponse:
    # Gate staff see their own verification history; Admin sees all logs.
    staff_filter = actor.id if actor.role == UserRole.GATE_STAFF.value else None
    return entry_service.list_entry_logs(
        db,
        gate_staff_id=staff_filter,
        verification_method=verification_method,
        result=result,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.delete("/logs/{log_id}")
def delete_single_entry_log(
    log_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, object]:
    return entry_service.delete_entry_log(
        db,
        log_id=log_id,
        actor=admin,
        ip_address=get_client_ip(request),
    )


@router.delete("/logs")
def clear_all_entry_logs(
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, object]:
    return entry_service.delete_all_entry_logs(
        db,
        actor=admin,
        ip_address=get_client_ip(request),
    )
