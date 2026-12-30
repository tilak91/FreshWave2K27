from __future__ import annotations

import threading

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import AppError
from app.core.security import (
    generate_pass_code,
    generate_qr_token,
    generate_student_uid,
    hash_qr_token,
    normalize_roll_number,
    utc_now,
)
from app.models.pass_model import Pass, PassStatus
from app.models.student import Student
from app.models.user import User
from app.schemas.pass_schema import IssuedPassResponse, PassSummary
from app.schemas.student import (
    StudentCreateRequest,
    StudentListResponse,
    StudentRegistrationResponse,
    StudentResponse,
    StudentUpdateRequest,
)
from app.services.audit_service import record_audit_log
from app.services.email_service import send_pass_email
from app.services.pdf_service import generate_pass_pdf_bytes
from app.services.settings_service import get_or_create_event_settings

# SQLite does not support SELECT ... FOR UPDATE; serialize capacity checks in-process for SQLite tests.
_sqlite_registration_lock = threading.Lock()


def _to_pass_summary(pass_obj: Pass | None) -> PassSummary | None:
    if pass_obj is None:
        return None
    return PassSummary(
        id=pass_obj.id,
        pass_id=pass_obj.pass_id,
        category=pass_obj.category,
        status=pass_obj.status,
        checked_in_at=pass_obj.checked_in_at,
        check_in_method=pass_obj.check_in_method,
        checked_in_by_username=pass_obj.checked_in_staff.username if pass_obj.checked_in_staff else None,
        revocation_reason=pass_obj.revocation_reason,
        created_at=pass_obj.created_at,
        revoked_at=pass_obj.revoked_at,
    )


def _select_current_pass(passes: list[Pass]) -> Pass | None:
    if not passes:
        return None
    # Prefer ACTIVE, then USED, then latest REVOKED
    for status in (PassStatus.ACTIVE.value, PassStatus.USED.value):
        for p in passes:
            if p.status == status:
                return p
    return max(passes, key=lambda p: p.id)


def serialize_student(student: Student) -> StudentResponse:
    current = _select_current_pass(list(student.passes))
    return StudentResponse(
        id=student.id,
        student_uid=student.student_uid,
        full_name=student.full_name,
        email=student.email,
        roll_number=student.roll_number,
        normalized_roll_number=student.normalized_roll_number,
        mobile_number=student.mobile_number,
        branch=student.branch,
        academic_year=student.academic_year,
        payment_mode=student.payment_mode or "Cash",
        is_hidden=bool(student.is_hidden),
        created_by=student.created_by,
        created_by_username=student.creator.username if student.creator else None,
        created_at=student.created_at,
        updated_at=student.updated_at,
        current_pass=_to_pass_summary(current),
        pass_count=len(student.passes),
    )


def _generate_unique_pass_code(db: Session) -> str:
    for _ in range(10):
        candidate = generate_pass_code()
        if db.scalar(select(Pass.id).where(Pass.pass_id == candidate)) is None:
            return candidate
    raise AppError("Could not allocate a unique pass ID. Please retry.", status_code=500, code="PASS_ID_ERROR")


def _generate_unique_student_uid(db: Session) -> str:
    for _ in range(10):
        candidate = generate_student_uid()
        if db.scalar(select(Student.id).where(Student.student_uid == candidate)) is None:
            return candidate
    raise AppError("Could not allocate a unique student ID. Please retry.", status_code=500, code="STUDENT_ID_ERROR")


def check_roll_availability(db: Session, roll_number: str) -> dict[str, object]:
    norm = normalize_roll_number(roll_number)
    if len(norm) < 2:
        return {"normalized_roll_number": norm, "exists": False, "valid": False}
    existing = db.scalar(
        select(Student).options(joinedload(Student.passes)).where(Student.normalized_roll_number == norm)
    )
    if existing is None:
        return {"normalized_roll_number": norm, "exists": False, "valid": True}
    return {
        "normalized_roll_number": norm,
        "exists": True,
        "valid": True,
        "student_name": existing.full_name,
        "branch": existing.branch,
    }


def _register_student_tx(
    db: Session,
    *,
    data: StudentCreateRequest,
    actor: User,
    ip_address: str | None = None,
) -> StudentRegistrationResponse:
    # Acquire transactional lock on event_settings row (PostgreSQL FOR UPDATE)
    cfg = get_or_create_event_settings(db, for_update=True)

    if not cfg.registration_enabled:
        raise AppError(
            "Registrations are currently closed by the administrator.",
            status_code=403,
            code="REGISTRATION_CLOSED",
        )

    current_count = int(db.scalar(select(func.count(Student.id))) or 0)
    if current_count >= cfg.registration_capacity:
        raise AppError(
            f"Registration capacity reached ({cfg.registration_capacity}/{cfg.registration_capacity}). No more slots available.",
            status_code=409,
            code="CAPACITY_REACHED",
        )

    norm_roll = normalize_roll_number(data.roll_number)
    duplicate = db.scalar(select(Student.id).where(Student.normalized_roll_number == norm_roll))
    if duplicate is not None:
        raise AppError(
            f"A student with roll number '{data.roll_number}' is already registered.",
            status_code=409,
            code="DUPLICATE_ROLL_NUMBER",
        )

    student = Student(
        student_uid=_generate_unique_student_uid(db),
        full_name=data.full_name,
        email=data.email,
        roll_number=data.roll_number,
        normalized_roll_number=norm_roll,
        mobile_number=data.mobile_number,
        branch=data.branch,
        academic_year=data.academic_year,
        payment_mode=data.payment_mode,
        is_hidden=False,
        created_by=actor.id,
    )
    db.add(student)

    try:
        db.flush()

        raw_qr_token = generate_qr_token()
        token_hash = hash_qr_token(raw_qr_token)
        pass_record = Pass(
            pass_id=_generate_unique_pass_code(db),
            student_id=student.id,
            qr_token_hash=token_hash,
            category=cfg.pass_category,
            status=PassStatus.ACTIVE.value,
            created_by=actor.id,
        )
        db.add(pass_record)
        db.flush()

        record_audit_log(
            db,
            actor_user_id=actor.id,
            action="STUDENT_REGISTERED",
            entity_type="student",
            entity_id=student.id,
            details={
                "student_uid": student.student_uid,
                "roll_number": student.roll_number,
                "email": student.email,
                "branch": student.branch,
                "payment_mode": student.payment_mode,
                "pass_id": pass_record.pass_id,
            },
            ip_address=ip_address,
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(
            f"A student with roll number '{data.roll_number}' is already registered.",
            status_code=409,
            code="DUPLICATE_ROLL_NUMBER",
        ) from exc

    loaded = db.scalar(
        select(Student)
        .options(
            joinedload(Student.creator),
            joinedload(Student.passes).joinedload(Pass.checked_in_staff),
        )
        .where(Student.id == student.id)
    )
    assert loaded is not None

    # Deliver PDF pass by email AFTER committing registration so email errors
    # can never roll back or duplicate student/pass records.
    email_sent = False
    email_message = "No email address supplied."
    if loaded.email:
        try:
            pdf_bytes = generate_pass_pdf_bytes(
                student=loaded,
                pass_record=pass_record,
                raw_qr_token=raw_qr_token,
                event_settings=cfg,
            )
            email_sent, email_message = send_pass_email(
                to_email=loaded.email,
                student=loaded,
                pass_record=pass_record,
                pdf_bytes=pdf_bytes,
                event_settings=cfg,
            )
        except Exception:
            email_sent = False
            email_message = "Registration saved, but generating or sending the pass email failed."

        record_audit_log(
            db,
            actor_user_id=actor.id,
            action="PASS_EMAIL_SENT" if email_sent else "PASS_EMAIL_FAILED",
            entity_type="pass",
            entity_id=pass_record.pass_id,
            details={"email": loaded.email, "status": email_message},
            ip_address=ip_address,
            commit=True,
        )

    issued_pass = IssuedPassResponse(
        id=pass_record.id,
        pass_id=pass_record.pass_id,
        category=pass_record.category,
        status=pass_record.status,
        checked_in_at=pass_record.checked_in_at,
        check_in_method=pass_record.check_in_method,
        checked_in_by_username=None,
        revocation_reason=pass_record.revocation_reason,
        created_at=pass_record.created_at,
        revoked_at=pass_record.revoked_at,
        qr_token=raw_qr_token,
    )

    remaining = max(0, cfg.registration_capacity - (current_count + 1))
    return StudentRegistrationResponse(
        student=serialize_student(loaded),
        pass_info=issued_pass,
        remaining_capacity=remaining,
        email_sent=email_sent,
        email_message=email_message,
    )


def register_student(
    db: Session,
    *,
    data: StudentCreateRequest,
    actor: User,
    ip_address: str | None = None,
) -> StudentRegistrationResponse:
    if db.bind is not None and db.bind.dialect.name == "sqlite":
        with _sqlite_registration_lock:
            return _register_student_tx(db, data=data, actor=actor, ip_address=ip_address)
    return _register_student_tx(db, data=data, actor=actor, ip_address=ip_address)


def list_students(
    db: Session,
    *,
    search: str | None = None,
    branch: str | None = None,
    academic_year: str | None = None,
    pass_status: str | None = None,
    entry_status: str | None = None,
    verification_method: str | None = None,
    created_by: int | None = None,
    page: int = 1,
    page_size: int = 25,
) -> StudentListResponse:
    stmt = (
        select(Student)
        .options(
            joinedload(Student.creator),
            joinedload(Student.passes).joinedload(Pass.checked_in_staff),
        )
        .where(Student.is_hidden == False)  # noqa: E712
    )

    if search:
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

    if branch:
        stmt = stmt.where(Student.branch == branch)
    if academic_year:
        stmt = stmt.where(Student.academic_year == academic_year)
    if created_by is not None:
        stmt = stmt.where(Student.created_by == created_by)

    all_students = list(db.scalars(stmt.order_by(Student.created_at.desc())).unique().all())

    # Apply pass/entry filters cleanly against each student's current effective pass
    filtered: list[Student] = []
    for st in all_students:
        curr = _select_current_pass(list(st.passes))
        if pass_status and (curr is None or curr.status != pass_status):
            continue
        if entry_status == "CHECKED_IN" and (curr is None or curr.status != PassStatus.USED.value):
            continue
        if entry_status == "PENDING" and (curr is None or curr.status != PassStatus.ACTIVE.value):
            continue
        if entry_status == "REVOKED" and (curr is None or curr.status != PassStatus.REVOKED.value):
            continue
        if verification_method and (curr is None or curr.check_in_method != verification_method):
            continue
        filtered.append(st)

    total = len(filtered)
    start = max(0, (page - 1) * page_size)
    page_items = filtered[start : start + page_size]

    return StudentListResponse(
        items=[serialize_student(s) for s in page_items],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_student_detail(db: Session, student_id: int) -> StudentResponse:
    st = db.scalar(
        select(Student)
        .options(
            joinedload(Student.creator),
            joinedload(Student.passes).joinedload(Pass.checked_in_staff),
        )
        .where(Student.id == student_id)
    )
    if st is None:
        raise AppError("Student not found.", status_code=404, code="STUDENT_NOT_FOUND")
    return serialize_student(st)


def update_student(
    db: Session,
    *,
    student_id: int,
    data: StudentUpdateRequest,
    actor: User,
    ip_address: str | None = None,
) -> StudentResponse:
    st = db.get(Student, student_id)
    if st is None:
        raise AppError("Student not found.", status_code=404, code="STUDENT_NOT_FOUND")

    changes: dict[str, object] = {}
    if data.full_name is not None and data.full_name != st.full_name:
        changes["full_name"] = {"from": st.full_name, "to": data.full_name}
        st.full_name = data.full_name

    if data.email is not None and data.email != st.email:
        changes["email"] = {"from": st.email, "to": data.email}
        st.email = data.email

    if data.roll_number is not None and data.roll_number != st.roll_number:
        new_norm = normalize_roll_number(data.roll_number)
        clash = db.scalar(
            select(Student.id).where(Student.normalized_roll_number == new_norm, Student.id != st.id)
        )
        if clash is not None:
            raise AppError(
                f"Roll number '{data.roll_number}' is already registered to another student.",
                status_code=409,
                code="DUPLICATE_ROLL_NUMBER",
            )
        changes["roll_number"] = {"from": st.roll_number, "to": data.roll_number}
        st.roll_number = data.roll_number
        st.normalized_roll_number = new_norm

    if data.mobile_number is not None and data.mobile_number != st.mobile_number:
        changes["mobile_number"] = {"from": st.mobile_number, "to": data.mobile_number}
        st.mobile_number = data.mobile_number

    if data.branch is not None and data.branch != st.branch:
        changes["branch"] = {"from": st.branch, "to": data.branch}
        st.branch = data.branch

    if data.academic_year is not None and data.academic_year != st.academic_year:
        changes["academic_year"] = {"from": st.academic_year, "to": data.academic_year}
        st.academic_year = data.academic_year

    if data.payment_mode is not None and data.payment_mode != st.payment_mode:
        changes["payment_mode"] = {"from": st.payment_mode, "to": data.payment_mode}
        st.payment_mode = data.payment_mode

    try:
        record_audit_log(
            db,
            actor_user_id=actor.id,
            action="STUDENT_UPDATED",
            entity_type="student",
            entity_id=st.id,
            details={"changes": changes},
            ip_address=ip_address,
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError("Duplicate roll number conflict.", status_code=409, code="DUPLICATE_ROLL_NUMBER") from exc

    return get_student_detail(db, st.id)


def remove_checked_in_student_record(
    db: Session,
    *,
    student_id: int,
    actor: User,
    ip_address: str | None = None,
) -> dict[str, object]:
    """Soft-delete (hide) a checked-in student record from admin/operator lists.

    NEVER deletes or modifies the student's Pass status, check-in timestamp,
    check-in method, or normalized roll number uniqueness lock.
    """
    st = db.scalar(
        select(Student)
        .options(joinedload(Student.passes))
        .where(Student.id == student_id)
    )
    if st is None:
        raise AppError("Student not found.", status_code=404, code="STUDENT_NOT_FOUND")

    curr = _select_current_pass(list(st.passes))
    if curr is None or curr.status != PassStatus.USED.value:
        raise AppError(
            "Only checked-in student records can be removed using this action.",
            status_code=409,
            code="STUDENT_NOT_CHECKED_IN",
        )

    if st.is_hidden:
        raise AppError("This student record has already been removed.", status_code=409, code="ALREADY_REMOVED")

    st.is_hidden = True
    st.hidden_at = utc_now()

    record_audit_log(
        db,
        actor_user_id=actor.id,
        action="CHECKED_IN_STUDENT_RECORD_DELETED",
        entity_type="student",
        entity_id=st.id,
        details={
            "roll_number": st.roll_number,
            "pass_id": curr.pass_id,
            "pass_status_preserved": curr.status,
        },
        ip_address=ip_address,
    )
    db.commit()
    return {
        "deleted": True,
        "student_id": st.id,
        "pass_id": curr.pass_id,
        "pass_status_preserved": curr.status,
    }


def revoke_pass(
    db: Session,
    *,
    pass_id: int,
    reason: str,
    actor: User,
    ip_address: str | None = None,
) -> PassSummary:
    pass_obj = db.scalar(
        select(Pass).options(joinedload(Pass.checked_in_staff), joinedload(Pass.student)).where(Pass.id == pass_id)
    )
    if pass_obj is None:
        raise AppError("Pass not found.", status_code=404, code="PASS_NOT_FOUND")
    if pass_obj.status == PassStatus.REVOKED.value:
        raise AppError("Pass is already revoked.", status_code=409, code="ALREADY_REVOKED")
    if pass_obj.status == PassStatus.USED.value:
        raise AppError("Cannot revoke a pass that has already been checked in.", status_code=409, code="PASS_ALREADY_USED")

    pass_obj.status = PassStatus.REVOKED.value
    pass_obj.revoked_at = utc_now()
    pass_obj.revocation_reason = reason.strip()

    record_audit_log(
        db,
        actor_user_id=actor.id,
        action="PASS_REVOKED",
        entity_type="pass",
        entity_id=pass_obj.pass_id,
        details={"student_id": pass_obj.student_id, "reason": pass_obj.revocation_reason},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(pass_obj)
    return _to_pass_summary(pass_obj)  # type: ignore[return-value]


def replace_pass(
    db: Session,
    *,
    pass_id: int,
    reason: str,
    category: str | None,
    actor: User,
    ip_address: str | None = None,
) -> dict[str, object]:
    old_pass = db.scalar(
        select(Pass)
        .options(joinedload(Pass.student).joinedload(Student.creator))
        .where(Pass.id == pass_id)
    )
    if old_pass is None:
        raise AppError("Pass not found.", status_code=404, code="PASS_NOT_FOUND")

    student = old_pass.student

    # Check if student has already been checked in on any pass
    used_pass = db.scalar(
        select(Pass).where(Pass.student_id == student.id, Pass.status == PassStatus.USED.value)
    )
    if used_pass is not None:
        raise AppError(
            "Cannot issue a replacement pass because this student has already checked in.",
            status_code=409,
            code="STUDENT_ALREADY_CHECKED_IN",
        )

    cfg = get_or_create_event_settings(db)
    now = utc_now()

    # Revoke any existing ACTIVE passes for this student before issuing replacement
    active_passes = list(
        db.scalars(select(Pass).where(Pass.student_id == student.id, Pass.status == PassStatus.ACTIVE.value)).all()
    )
    for ap in active_passes:
        ap.status = PassStatus.REVOKED.value
        ap.revoked_at = now
        ap.revocation_reason = f"Replaced: {reason.strip()}"

    db.flush()

    raw_qr_token = generate_qr_token()
    new_pass = Pass(
        pass_id=_generate_unique_pass_code(db),
        student_id=student.id,
        qr_token_hash=hash_qr_token(raw_qr_token),
        category=(category or old_pass.category or cfg.pass_category).strip(),
        status=PassStatus.ACTIVE.value,
        created_by=actor.id,
    )
    db.add(new_pass)
    db.flush()

    for ap in active_passes:
        ap.replaced_by_pass_id = new_pass.id

    record_audit_log(
        db,
        actor_user_id=actor.id,
        action="PASS_REPLACED",
        entity_type="pass",
        entity_id=new_pass.pass_id,
        details={
            "student_id": student.id,
            "roll_number": student.roll_number,
            "previous_pass_id": old_pass.pass_id,
            "reason": reason.strip(),
        },
        ip_address=ip_address,
    )
    db.commit()

    return {
        "student": get_student_detail(db, student.id),
        "pass_info": IssuedPassResponse(
            id=new_pass.id,
            pass_id=new_pass.pass_id,
            category=new_pass.category,
            status=new_pass.status,
            checked_in_at=None,
            check_in_method=None,
            checked_in_by_username=None,
            revocation_reason=None,
            created_at=new_pass.created_at,
            revoked_at=None,
            qr_token=raw_qr_token,
        ),
        "revoked_pass_ids": [ap.pass_id for ap in active_passes],
    }
