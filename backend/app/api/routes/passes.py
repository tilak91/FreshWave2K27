from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_client_ip, require_roles
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.security import verify_qr_token_hash
from app.models.pass_model import Pass
from app.models.user import User, UserRole
from app.schemas.pass_schema import (
    PassPdfRequest,
    PassReplaceRequest,
    PassRevokeRequest,
    PassSummary,
)
from app.services import student_service
from app.services.pdf_service import generate_pass_pdf_bytes
from app.services.settings_service import get_or_create_event_settings

router = APIRouter(prefix="/passes", tags=["Passes"])


@router.post("/{pass_id}/pdf")
def download_pass_pdf(
    pass_id: str,
    payload: PassPdfRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.REGISTRATION_OPERATOR)),
) -> Response:
    """Generate and stream the PDF pass after verifying the supplied raw QR token against the DB hash."""
    pass_obj = db.scalar(
        select(Pass).options(joinedload(Pass.student)).where(Pass.pass_id == pass_id)
    )
    if pass_obj is None:
        raise AppError("Pass not found.", status_code=404, code="PASS_NOT_FOUND")

    if not verify_qr_token_hash(payload.qr_token, pass_obj.qr_token_hash):
        raise AppError(
            "Supplied QR token does not match this pass.",
            status_code=403,
            code="QR_TOKEN_MISMATCH",
        )

    event_cfg = get_or_create_event_settings(db)
    pdf_bytes = generate_pass_pdf_bytes(
        student=pass_obj.student,
        pass_record=pass_obj,
        raw_qr_token=payload.qr_token.strip(),
        event_settings=event_cfg,
    )
    filename = f"FreshWave2026_{pass_obj.student.normalized_roll_number}_{pass_obj.pass_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.post("/{pass_db_id}/revoke", response_model=PassSummary)
def revoke_pass(
    pass_db_id: int,
    payload: PassRevokeRequest,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> PassSummary:
    return student_service.revoke_pass(
        db,
        pass_id=pass_db_id,
        reason=payload.reason,
        actor=admin,
        ip_address=get_client_ip(request),
    )


@router.post("/{pass_db_id}/replace")
def replace_pass(
    pass_db_id: int,
    payload: PassReplaceRequest,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, object]:
    return student_service.replace_pass(
        db,
        pass_id=pass_db_id,
        reason=payload.reason,
        category=payload.category,
        actor=admin,
        ip_address=get_client_ip(request),
    )
