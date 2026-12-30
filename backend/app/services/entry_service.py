from __future__ import annotations

from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import AppError
from app.core.security import hash_qr_token, normalize_roll_number, utc_now
from app.models.entry_log import EntryLog, VerificationMethod, VerificationResult
from app.models.pass_model import Pass, PassStatus
from app.models.student import Student
from app.models.user import User
from app.schemas.entry import (
    EntryLogItem,
    EntryLogListResponse,
    EntryVerificationResponse,
    ManualLookupResponse,
    VerifiedPassBrief,
    VerifiedStudentBrief,
)
from app.services.audit_service import record_audit_log


def _student_brief(student: Student) -> VerifiedStudentBrief:
    return VerifiedStudentBrief(
        full_name=student.full_name,
        roll_number=student.roll_number,
        branch=student.branch,
        academic_year=student.academic_year,
    )


def _pass_brief(pass_obj: Pass) -> VerifiedPassBrief:
    return VerifiedPassBrief(
        pass_id=pass_obj.pass_id,
        category=pass_obj.category,
        status=pass_obj.status,
        checked_in_at=pass_obj.checked_in_at,
        check_in_method=pass_obj.check_in_method,
    )


def _pick_pass_for_student(passes: list[Pass]) -> Pass | None:
    if not passes:
        return None
    for status in (PassStatus.ACTIVE.value, PassStatus.USED.value):
        for p in passes:
            if p.status == status:
                return p
    return max(passes, key=lambda p: p.id)


def _log_entry(
    db: Session,
    *,
    gate_staff_id: int,
    method: VerificationMethod,
    result: VerificationResult,
    pass_db_id: int | None = None,
    student_id: int | None = None,
    queried_roll_number: str | None = None,
    rejection_reason: str | None = None,
    id_card_confirmed: bool = False,
) -> EntryLog:
    entry = EntryLog(
        pass_id=pass_db_id,
        student_id=student_id,
        gate_staff_id=gate_staff_id,
        scan_time=utc_now(),
        verification_method=method.value,
        result=result.value,
        queried_roll_number=queried_roll_number,
        rejection_reason=rejection_reason,
        id_card_confirmed=id_card_confirmed,
    )
    db.add(entry)
    return entry


def verify_qr_entry(
    db: Session,
    *,
    raw_qr_token: str,
    staff: User,
    ip_address: str | None = None,
) -> tuple[int, EntryVerificationResponse]:
    now = utc_now()
    cleaned_token = raw_qr_token.strip()
    if not cleaned_token:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.QR_SCAN,
            result=VerificationResult.INVALID_PASS,
            rejection_reason="Empty QR payload",
        )
        db.commit()
        return 404, EntryVerificationResponse(
            approved=False,
            result=VerificationResult.INVALID_PASS.value,
            verification_method=VerificationMethod.QR_SCAN.value,
            message="INVALID PASS",
            timestamp=now,
        )

    token_hash = hash_qr_token(cleaned_token)
    pass_obj = db.scalar(
        select(Pass).options(joinedload(Pass.student)).where(Pass.qr_token_hash == token_hash)
    )

    if pass_obj is None:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.QR_SCAN,
            result=VerificationResult.INVALID_PASS,
            rejection_reason="Unrecognized QR token hash",
        )
        db.commit()
        return 404, EntryVerificationResponse(
            approved=False,
            result=VerificationResult.INVALID_PASS.value,
            verification_method=VerificationMethod.QR_SCAN.value,
            message="INVALID PASS",
            timestamp=now,
        )

    student = pass_obj.student

    # Atomic one-time check-in update. Only ONE concurrent request gets rowcount == 1.
    result_proxy = db.execute(
        update(Pass)
        .where(Pass.id == pass_obj.id, Pass.status == PassStatus.ACTIVE.value)
        .values(
            status=PassStatus.USED.value,
            checked_in_at=now,
            checked_in_by=staff.id,
            check_in_method=VerificationMethod.QR_SCAN.value,
        )
    )

    if result_proxy.rowcount == 1:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.QR_SCAN,
            result=VerificationResult.APPROVED,
            pass_db_id=pass_obj.id,
            student_id=student.id,
            queried_roll_number=student.normalized_roll_number,
            id_card_confirmed=False,
        )
        record_audit_log(
            db,
            actor_user_id=staff.id,
            action="ENTRY_APPROVED_QR",
            entity_type="pass",
            entity_id=pass_obj.pass_id,
            details={"student_id": student.id, "roll_number": student.roll_number},
            ip_address=ip_address,
        )
        db.commit()
        # Re-read updated pass state cleanly
        db.expire(pass_obj)
        refreshed = db.scalar(select(Pass).options(joinedload(Pass.student)).where(Pass.id == pass_obj.id))
        assert refreshed is not None
        return 200, EntryVerificationResponse(
            approved=True,
            result=VerificationResult.APPROVED.value,
            verification_method=VerificationMethod.QR_SCAN.value,
            message="ENTRY APPROVED",
            student=_student_brief(refreshed.student),
            pass_info=_pass_brief(refreshed),
            checked_in_at=refreshed.checked_in_at,
            timestamp=now,
        )

    # Row was NOT ACTIVE — re-read latest committed status
    db.expire(pass_obj)
    latest = db.scalar(select(Pass).options(joinedload(Pass.student)).where(Pass.id == pass_obj.id))
    assert latest is not None

    if latest.status == PassStatus.REVOKED.value:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.QR_SCAN,
            result=VerificationResult.REVOKED,
            pass_db_id=latest.id,
            student_id=latest.student_id,
            queried_roll_number=latest.student.normalized_roll_number,
            rejection_reason=latest.revocation_reason or "Pass revoked by administrator",
        )
        db.commit()
        return 409, EntryVerificationResponse(
            approved=False,
            result=VerificationResult.REVOKED.value,
            verification_method=VerificationMethod.QR_SCAN.value,
            message="ENTRY DENIED – PASS REVOKED",
            student=_student_brief(latest.student),
            pass_info=_pass_brief(latest),
            timestamp=now,
        )

    # Already checked in (either via QR or Manual verification)
    _log_entry(
        db,
        gate_staff_id=staff.id,
        method=VerificationMethod.QR_SCAN,
        result=VerificationResult.ALREADY_CHECKED_IN,
        pass_db_id=latest.id,
        student_id=latest.student_id,
        queried_roll_number=latest.student.normalized_roll_number,
        rejection_reason=f"Already checked in via {latest.check_in_method or 'UNKNOWN'}",
    )
    db.commit()
    return 409, EntryVerificationResponse(
        approved=False,
        result=VerificationResult.ALREADY_CHECKED_IN.value,
        verification_method=VerificationMethod.QR_SCAN.value,
        message="ALREADY CHECKED IN",
        student=_student_brief(latest.student),
        pass_info=_pass_brief(latest),
        checked_in_at=latest.checked_in_at,
        timestamp=now,
    )


def manual_lookup_by_roll(
    db: Session,
    *,
    roll_number: str,
    staff: User,
) -> tuple[int, ManualLookupResponse]:
    """Exact normalized roll-number lookup for manual gate verification."""
    norm = normalize_roll_number(roll_number)
    if len(norm) < 2:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.MANUAL_ROLL_NUMBER,
            result=VerificationResult.REJECTED,
            queried_roll_number=norm or None,
            rejection_reason="Invalid roll number format",
        )
        db.commit()
        return 400, ManualLookupResponse(
            found=False,
            eligible_for_entry=False,
            result=VerificationResult.REJECTED.value,
            message="Please enter a valid roll number.",
        )

    student = db.scalar(
        select(Student)
        .options(joinedload(Student.passes))
        .where(Student.normalized_roll_number == norm)
    )

    if student is None:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.MANUAL_ROLL_NUMBER,
            result=VerificationResult.NOT_FOUND,
            queried_roll_number=norm,
            rejection_reason="No student found for exact roll number",
        )
        db.commit()
        return 404, ManualLookupResponse(
            found=False,
            eligible_for_entry=False,
            result=VerificationResult.NOT_FOUND.value,
            message=f"No registered student found for roll number '{roll_number.strip().upper()}'.",
        )

    pass_obj = _pick_pass_for_student(list(student.passes))
    if pass_obj is None:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.MANUAL_ROLL_NUMBER,
            result=VerificationResult.REJECTED,
            student_id=student.id,
            queried_roll_number=norm,
            rejection_reason="No pass associated with student",
        )
        db.commit()
        return 409, ManualLookupResponse(
            found=True,
            eligible_for_entry=False,
            result=VerificationResult.REJECTED.value,
            message="No entry pass is associated with this student.",
            student=_student_brief(student),
        )

    if pass_obj.status == PassStatus.REVOKED.value:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.MANUAL_ROLL_NUMBER,
            result=VerificationResult.REVOKED,
            pass_db_id=pass_obj.id,
            student_id=student.id,
            queried_roll_number=norm,
            rejection_reason=pass_obj.revocation_reason or "Pass revoked by administrator",
        )
        db.commit()
        return 200, ManualLookupResponse(
            found=True,
            eligible_for_entry=False,
            result=VerificationResult.REVOKED.value,
            message="ENTRY DENIED – PASS REVOKED",
            student=_student_brief(student),
            pass_info=_pass_brief(pass_obj),
        )

    if pass_obj.status == PassStatus.USED.value:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.MANUAL_ROLL_NUMBER,
            result=VerificationResult.ALREADY_CHECKED_IN,
            pass_db_id=pass_obj.id,
            student_id=student.id,
            queried_roll_number=norm,
            rejection_reason=f"Already checked in via {pass_obj.check_in_method or 'UNKNOWN'}",
        )
        db.commit()
        return 200, ManualLookupResponse(
            found=True,
            eligible_for_entry=False,
            result=VerificationResult.ALREADY_CHECKED_IN.value,
            message="ALREADY CHECKED IN",
            student=_student_brief(student),
            pass_info=_pass_brief(pass_obj),
            checked_in_at=pass_obj.checked_in_at,
        )

    # Active and eligible for manual verification (NOT yet checked in!)
    return 200, ManualLookupResponse(
        found=True,
        eligible_for_entry=True,
        result="READY_FOR_ID_CHECK",
        message="Student pass is active. Verify physical College ID card before approving entry.",
        student=_student_brief(student),
        pass_info=_pass_brief(pass_obj),
    )


def confirm_manual_entry(
    db: Session,
    *,
    roll_number: str,
    id_card_confirmed: bool,
    staff: User,
    ip_address: str | None = None,
) -> tuple[int, EntryVerificationResponse]:
    now = utc_now()
    norm = normalize_roll_number(roll_number)

    if not id_card_confirmed:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.MANUAL_ROLL_NUMBER,
            result=VerificationResult.REJECTED,
            queried_roll_number=norm or None,
            rejection_reason="Physical College ID confirmation required",
            id_card_confirmed=False,
        )
        db.commit()
        return 400, EntryVerificationResponse(
            approved=False,
            result=VerificationResult.REJECTED.value,
            verification_method=VerificationMethod.MANUAL_ROLL_NUMBER.value,
            message="Physical College ID card confirmation is mandatory for manual entry.",
            timestamp=now,
        )

    student = db.scalar(
        select(Student)
        .options(joinedload(Student.passes))
        .where(Student.normalized_roll_number == norm)
    )
    if student is None:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.MANUAL_ROLL_NUMBER,
            result=VerificationResult.NOT_FOUND,
            queried_roll_number=norm,
            rejection_reason="Student not found during manual confirmation",
            id_card_confirmed=True,
        )
        db.commit()
        return 404, EntryVerificationResponse(
            approved=False,
            result=VerificationResult.NOT_FOUND.value,
            verification_method=VerificationMethod.MANUAL_ROLL_NUMBER.value,
            message="Student record not found.",
            timestamp=now,
        )

    pass_obj = _pick_pass_for_student(list(student.passes))
    if pass_obj is None:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.MANUAL_ROLL_NUMBER,
            result=VerificationResult.REJECTED,
            student_id=student.id,
            queried_roll_number=norm,
            rejection_reason="No pass associated with student",
            id_card_confirmed=True,
        )
        db.commit()
        return 409, EntryVerificationResponse(
            approved=False,
            result=VerificationResult.REJECTED.value,
            verification_method=VerificationMethod.MANUAL_ROLL_NUMBER.value,
            message="No entry pass is associated with this student.",
            student=_student_brief(student),
            timestamp=now,
        )

    # Atomic check-in shared with QR verification
    result_proxy = db.execute(
        update(Pass)
        .where(Pass.id == pass_obj.id, Pass.status == PassStatus.ACTIVE.value)
        .values(
            status=PassStatus.USED.value,
            checked_in_at=now,
            checked_in_by=staff.id,
            check_in_method=VerificationMethod.MANUAL_ROLL_NUMBER.value,
        )
    )

    if result_proxy.rowcount == 1:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.MANUAL_ROLL_NUMBER,
            result=VerificationResult.APPROVED,
            pass_db_id=pass_obj.id,
            student_id=student.id,
            queried_roll_number=norm,
            id_card_confirmed=True,
        )
        record_audit_log(
            db,
            actor_user_id=staff.id,
            action="ENTRY_APPROVED_MANUAL",
            entity_type="pass",
            entity_id=pass_obj.pass_id,
            details={
                "student_id": student.id,
                "roll_number": student.roll_number,
                "id_card_confirmed": True,
            },
            ip_address=ip_address,
        )
        db.commit()
        db.expire(pass_obj)
        refreshed = db.scalar(select(Pass).options(joinedload(Pass.student)).where(Pass.id == pass_obj.id))
        assert refreshed is not None
        return 200, EntryVerificationResponse(
            approved=True,
            result=VerificationResult.APPROVED.value,
            verification_method=VerificationMethod.MANUAL_ROLL_NUMBER.value,
            message="ENTRY APPROVED – MANUAL VERIFICATION",
            student=_student_brief(refreshed.student),
            pass_info=_pass_brief(refreshed),
            checked_in_at=refreshed.checked_in_at,
            timestamp=now,
        )

    db.expire(pass_obj)
    latest = db.scalar(select(Pass).options(joinedload(Pass.student)).where(Pass.id == pass_obj.id))
    assert latest is not None

    if latest.status == PassStatus.REVOKED.value:
        _log_entry(
            db,
            gate_staff_id=staff.id,
            method=VerificationMethod.MANUAL_ROLL_NUMBER,
            result=VerificationResult.REVOKED,
            pass_db_id=latest.id,
            student_id=latest.student_id,
            queried_roll_number=norm,
            rejection_reason=latest.revocation_reason or "Pass revoked by administrator",
            id_card_confirmed=True,
        )
        db.commit()
        return 409, EntryVerificationResponse(
            approved=False,
            result=VerificationResult.REVOKED.value,
            verification_method=VerificationMethod.MANUAL_ROLL_NUMBER.value,
            message="ENTRY DENIED – PASS REVOKED",
            student=_student_brief(latest.student),
            pass_info=_pass_brief(latest),
            timestamp=now,
        )

    _log_entry(
        db,
        gate_staff_id=staff.id,
        method=VerificationMethod.MANUAL_ROLL_NUMBER,
        result=VerificationResult.ALREADY_CHECKED_IN,
        pass_db_id=latest.id,
        student_id=latest.student_id,
        queried_roll_number=norm,
        rejection_reason=f"Already checked in via {latest.check_in_method or 'UNKNOWN'}",
        id_card_confirmed=True,
    )
    db.commit()
    return 409, EntryVerificationResponse(
        approved=False,
        result=VerificationResult.ALREADY_CHECKED_IN.value,
        verification_method=VerificationMethod.MANUAL_ROLL_NUMBER.value,
        message="ALREADY CHECKED IN",
        student=_student_brief(latest.student),
        pass_info=_pass_brief(latest),
        checked_in_at=latest.checked_in_at,
        timestamp=now,
    )


def serialize_entry_log(log: EntryLog) -> EntryLogItem:
    return EntryLogItem(
        id=log.id,
        pass_id=log.pass_record.pass_id if log.pass_record else None,
        student_name=log.student.full_name if log.student else None,
        roll_number=log.student.roll_number if log.student else None,
        branch=log.student.branch if log.student else None,
        queried_roll_number=log.queried_roll_number,
        gate_staff_id=log.gate_staff_id,
        gate_staff_username=log.gate_staff.username if log.gate_staff else "unknown",
        scan_time=log.scan_time,
        verification_method=log.verification_method,
        result=log.result,
        rejection_reason=log.rejection_reason,
        id_card_confirmed=log.id_card_confirmed,
    )


def list_entry_logs(
    db: Session,
    *,
    gate_staff_id: int | None = None,
    verification_method: str | None = None,
    result: str | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 30,
) -> EntryLogListResponse:
    stmt = (
        select(EntryLog)
        .options(
            joinedload(EntryLog.pass_record),
            joinedload(EntryLog.student),
            joinedload(EntryLog.gate_staff),
        )
        .order_by(EntryLog.scan_time.desc(), EntryLog.id.desc())
    )

    if gate_staff_id is not None:
        stmt = stmt.where(EntryLog.gate_staff_id == gate_staff_id)
    if verification_method:
        stmt = stmt.where(EntryLog.verification_method == verification_method)
    if result:
        stmt = stmt.where(EntryLog.result == result)
    if search:
        term = f"%{search.strip()}%"
        norm_term = f"%{normalize_roll_number(search)}%"
        student_subq = select(Student.id).where(
            or_(
                Student.full_name.ilike(term),
                Student.roll_number.ilike(term),
                Student.normalized_roll_number.ilike(norm_term),
            )
        )
        pass_subq = select(Pass.id).where(Pass.pass_id.ilike(term))
        stmt = stmt.where(
            or_(
                EntryLog.queried_roll_number.ilike(norm_term),
                EntryLog.student_id.in_(student_subq),
                EntryLog.pass_id.in_(pass_subq),
            )
        )

    rows = list(db.scalars(stmt).all())
    total = len(rows)
    start = max(0, (page - 1) * page_size)
    page_items = rows[start : start + page_size]

    return EntryLogListResponse(
        items=[serialize_entry_log(r) for r in page_items],
        total=total,
        page=page,
        page_size=page_size,
    )


def delete_entry_log(
    db: Session,
    *,
    log_id: int,
    actor: User,
    ip_address: str | None = None,
) -> dict[str, object]:
    """Delete a single entry log row. Never deletes or alters students or passes."""
    log = db.get(EntryLog, log_id)
    if log is None:
        raise AppError("Entry log not found.", status_code=404, code="LOG_NOT_FOUND")

    details = {
        "log_id": log.id,
        "result": log.result,
        "verification_method": log.verification_method,
    }
    db.delete(log)
    record_audit_log(
        db,
        actor_user_id=actor.id,
        action="ENTRY_LOG_DELETED",
        entity_type="entry_log",
        entity_id=log_id,
        details=details,
        ip_address=ip_address,
    )
    db.commit()
    return {"deleted": True, "log_id": log_id}


def delete_all_entry_logs(
    db: Session,
    *,
    actor: User,
    ip_address: str | None = None,
) -> dict[str, object]:
    """Delete all entry log rows. Never deletes or alters students or passes."""
    result = db.execute(delete(EntryLog))
    deleted_count = int(result.rowcount or 0)
    record_audit_log(
        db,
        actor_user_id=actor.id,
        action="ENTRY_LOGS_CLEARED",
        entity_type="entry_log",
        entity_id="all",
        details={"deleted_count": deleted_count},
        ip_address=ip_address,
    )
    db.commit()
    return {"deleted": True, "deleted_count": deleted_count}
