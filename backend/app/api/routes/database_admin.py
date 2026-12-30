from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_client_ip, require_roles
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.security import normalize_roll_number
from app.models.pass_model import Pass
from app.models.student import Student
from app.models.user import User, UserRole
from app.services.audit_service import record_audit_log
from app.services.student_service import serialize_student

router = APIRouter(prefix="/database", tags=["Database Management"])


def _hard_delete_student(
    db: Session,
    *,
    student: Student,
    actor: User,
    ip_address: str | None = None,
) -> dict[str, object]:
    pass_ids = [p.pass_id for p in student.passes]
    snapshot = {
        "student_id": student.id,
        "student_uid": student.student_uid,
        "full_name": student.full_name,
        "email": student.email,
        "roll_number": student.roll_number,
        "normalized_roll_number": student.normalized_roll_number,
        "was_hidden": bool(student.is_hidden),
        "deleted_pass_ids": pass_ids,
    }

    # Explicitly delete child passes so cascade works consistently across DB engines
    db.execute(delete(Pass).where(Pass.student_id == student.id))
    db.delete(student)

    record_audit_log(
        db,
        actor_user_id=actor.id,
        action="STUDENT_HARD_DELETED",
        entity_type="student",
        entity_id=snapshot["roll_number"],
        details=snapshot,
        ip_address=ip_address,
    )
    db.commit()
    return {
        "deleted": True,
        "roll_number": snapshot["roll_number"],
        "student_id": snapshot["student_id"],
        "deleted_passes": len(pass_ids),
    }


@router.get("/students")
def list_all_database_students(
    search: str | None = Query(default=None, max_length=100),
    visibility: str = Query(default="all", pattern="^(all|visible|hidden)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, object]:
    """List ALL students in the database, including soft-hidden/removed entries."""
    total_all = int(db.scalar(select(func.count(Student.id))) or 0)
    hidden_count = int(
        db.scalar(select(func.count(Student.id)).where(Student.is_hidden == True)) or 0  # noqa: E712
    )
    visible_count = total_all - hidden_count

    stmt = select(Student).options(
        joinedload(Student.creator),
        joinedload(Student.passes).joinedload(Pass.checked_in_staff),
    )

    if visibility == "visible":
        stmt = stmt.where(Student.is_hidden == False)  # noqa: E712
    elif visibility == "hidden":
        stmt = stmt.where(Student.is_hidden == True)  # noqa: E712

    if search and search.strip():
        q = search.strip()
        norm_q = normalize_roll_number(q)
        like_term = f"%{q}%"
        pass_subq = select(Pass.student_id).where(Pass.pass_id.ilike(like_term))
        conditions = [
            Student.full_name.ilike(like_term),
            Student.email.ilike(like_term),
            Student.roll_number.ilike(like_term),
            Student.student_uid.ilike(like_term),
            Student.id.in_(pass_subq),
        ]
        if norm_q:
            conditions.append(Student.normalized_roll_number.ilike(f"%{norm_q}%"))
        stmt = stmt.where(or_(*conditions))

    rows = list(db.scalars(stmt.order_by(Student.created_at.desc(), Student.id.desc())).unique().all())
    total = len(rows)
    start = max(0, (page - 1) * page_size)
    page_items = rows[start : start + page_size]

    return {
        "items": [serialize_student(s).model_dump(mode="json") for s in page_items],
        "total": total,
        "visible_count": visible_count,
        "hidden_count": hidden_count,
        "page": page,
        "page_size": page_size,
    }


@router.delete("/students/hidden/purge")
def purge_hidden_students(
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, object]:
    """Permanently delete all soft-hidden student records and their passes."""
    hidden_students = list(
        db.scalars(
            select(Student)
            .options(joinedload(Student.passes))
            .where(Student.is_hidden == True)  # noqa: E712
        )
        .unique()
        .all()
    )

    if not hidden_students:
        return {"deleted": True, "deleted_count": 0, "roll_numbers": []}

    roll_numbers = [s.roll_number for s in hidden_students]
    student_ids = [s.id for s in hidden_students]

    db.execute(delete(Pass).where(Pass.student_id.in_(student_ids)))
    db.execute(delete(Student).where(Student.id.in_(student_ids)))

    record_audit_log(
        db,
        actor_user_id=admin.id,
        action="HIDDEN_STUDENTS_PURGED",
        entity_type="student",
        entity_id="hidden_purge",
        details={"deleted_count": len(student_ids), "roll_numbers": roll_numbers},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {
        "deleted": True,
        "deleted_count": len(student_ids),
        "roll_numbers": roll_numbers,
    }


@router.delete("/students/by-roll/{roll_number}")
def hard_delete_student_by_roll(
    roll_number: str,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, object]:
    """Permanently delete a student by exact normalized roll number."""
    norm = normalize_roll_number(roll_number)
    student = db.scalar(
        select(Student)
        .options(joinedload(Student.passes))
        .where(Student.normalized_roll_number == norm)
    )
    if student is None:
        raise AppError(
            f"No student found in database for roll number '{roll_number.strip().upper()}'.",
            status_code=404,
            code="STUDENT_NOT_FOUND",
        )

    return _hard_delete_student(
        db,
        student=student,
        actor=admin,
        ip_address=get_client_ip(request),
    )


@router.delete("/students/{student_id}")
def hard_delete_student_by_id(
    student_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> dict[str, object]:
    """Permanently delete a student and their passes from the database."""
    student = db.scalar(
        select(Student)
        .options(joinedload(Student.passes))
        .where(Student.id == student_id)
    )
    if student is None:
        raise AppError("Student not found in database.", status_code=404, code="STUDENT_NOT_FOUND")

    return _hard_delete_student(
        db,
        student=student,
        actor=admin,
        ip_address=get_client_ip(request),
    )
