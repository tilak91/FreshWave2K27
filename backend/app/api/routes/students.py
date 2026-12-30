from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, require_roles
from app.core.database import get_db
from app.models.user import User, UserRole
from app.schemas.student import (
    StudentCreateRequest,
    StudentListResponse,
    StudentRegistrationResponse,
    StudentResponse,
    StudentUpdateRequest,
)
from app.services import student_service

router = APIRouter(prefix="/students", tags=["Students"])


@router.get("/check-roll")
def check_roll_number(
    roll_number: str = Query(..., min_length=1, max_length=64),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.REGISTRATION_OPERATOR)),
) -> dict[str, object]:
    return student_service.check_roll_availability(db, roll_number)


@router.post("", response_model=StudentRegistrationResponse, status_code=status.HTTP_201_CREATED)
def register_student(
    payload: StudentCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(UserRole.ADMIN, UserRole.REGISTRATION_OPERATOR)),
) -> StudentRegistrationResponse:
    return student_service.register_student(
        db,
        data=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )


@router.get("", response_model=StudentListResponse)
def list_students(
    search: str | None = Query(default=None, max_length=100),
    branch: str | None = Query(default=None, max_length=80),
    academic_year: str | None = Query(default=None, max_length=32),
    pass_status: str | None = Query(default=None, max_length=24),
    entry_status: str | None = Query(default=None, max_length=24),
    verification_method: str | None = Query(default=None, max_length=32),
    mine_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(UserRole.ADMIN, UserRole.REGISTRATION_OPERATOR)),
) -> StudentListResponse:
    created_by = actor.id if (mine_only and actor.role == UserRole.REGISTRATION_OPERATOR.value) else None
    return student_service.list_students(
        db,
        search=search,
        branch=branch,
        academic_year=academic_year,
        pass_status=pass_status,
        entry_status=entry_status,
        verification_method=verification_method,
        created_by=created_by,
        page=page,
        page_size=page_size,
    )


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.REGISTRATION_OPERATOR)),
) -> StudentResponse:
    return student_service.get_student_detail(db, student_id)


@router.patch("/{student_id}", response_model=StudentResponse)
def update_student(
    student_id: int,
    payload: StudentUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> StudentResponse:
    return student_service.update_student(
        db,
        student_id=student_id,
        data=payload,
        actor=admin,
        ip_address=get_client_ip(request),
    )


@router.delete("/{student_id}/checked-in")
def delete_checked_in_student_record(
    student_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, object]:
    """Admin-only soft removal of a checked-in student record without resetting check-in status."""
    return student_service.remove_checked_in_student_record(
        db,
        student_id=student_id,
        actor=admin,
        ip_address=get_client_ip(request),
    )
