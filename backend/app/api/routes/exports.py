from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_client_ip, require_roles
from app.core.database import get_db
from app.core.security import sanitize_csv_cell, utc_now
from app.models.entry_log import EntryLog
from app.models.pass_model import Pass
from app.models.student import Student
from app.models.user import User, UserRole
from app.services.audit_service import record_audit_log
from app.services.student_service import _select_current_pass

router = APIRouter(prefix="/exports", tags=["CSV Exports"])


@router.get("/students")
def export_students_csv(
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> StreamingResponse:
    rows = list(
        db.scalars(
            select(Student)
            .options(
                joinedload(Student.creator),
                joinedload(Student.passes).joinedload(Pass.checked_in_staff),
            )
            .order_by(Student.created_at.asc())
        )
        .unique()
        .all()
    )

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "Student UID",
            "Full Name",
            "Email",
            "Roll Number",
            "Normalized Roll Number",
            "Mobile Number",
            "Branch",
            "Academic Year",
            "Payment Mode",
            "Registered By",
            "Registered At (UTC)",
            "Pass ID",
            "Pass Category",
            "Pass Status",
            "Check-In Method",
            "Checked-In At (UTC)",
            "Verified By Gate Staff",
        ]
    )

    for st in rows:
        curr = _select_current_pass(list(st.passes))
        writer.writerow(
            [
                sanitize_csv_cell(st.student_uid),
                sanitize_csv_cell(st.full_name),
                sanitize_csv_cell(st.email or ""),
                sanitize_csv_cell(st.roll_number),
                sanitize_csv_cell(st.normalized_roll_number),
                sanitize_csv_cell(st.mobile_number),
                sanitize_csv_cell(st.branch),
                sanitize_csv_cell(st.academic_year),
                sanitize_csv_cell(st.payment_mode or "Cash"),
                sanitize_csv_cell(st.creator.username if st.creator else ""),
                sanitize_csv_cell(st.created_at.isoformat() if st.created_at else ""),
                sanitize_csv_cell(curr.pass_id if curr else ""),
                sanitize_csv_cell(curr.category if curr else ""),
                sanitize_csv_cell(curr.status if curr else ""),
                sanitize_csv_cell(curr.check_in_method if curr else ""),
                sanitize_csv_cell(curr.checked_in_at.isoformat() if curr and curr.checked_in_at else ""),
                sanitize_csv_cell(
                    curr.checked_in_staff.username if curr and curr.checked_in_staff else ""
                ),
            ]
        )

    record_audit_log(
        db,
        actor_user_id=admin.id,
        action="EXPORT_STUDENTS_CSV",
        entity_type="export",
        entity_id="students",
        details={"row_count": len(rows)},
        ip_address=get_client_ip(request),
        commit=True,
    )

    buffer.seek(0)
    filename = f"freshwave2026_students_{utc_now().strftime('%Y%m%d_%H%M%S')}.csv"
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/entry-logs")
def export_entry_logs_csv(
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> StreamingResponse:
    rows = list(
        db.scalars(
            select(EntryLog)
            .options(
                joinedload(EntryLog.pass_record),
                joinedload(EntryLog.student),
                joinedload(EntryLog.gate_staff),
            )
            .order_by(EntryLog.scan_time.desc())
        ).all()
    )

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "Log ID",
            "Timestamp (UTC)",
            "Verification Method",
            "Result",
            "Pass ID",
            "Student Name",
            "Roll Number",
            "Branch",
            "Queried Roll Number",
            "Physical ID Confirmed",
            "Gate Staff",
            "Rejection Reason",
        ]
    )

    for row in rows:
        writer.writerow(
            [
                sanitize_csv_cell(row.id),
                sanitize_csv_cell(row.scan_time.isoformat() if row.scan_time else ""),
                sanitize_csv_cell(row.verification_method),
                sanitize_csv_cell(row.result),
                sanitize_csv_cell(row.pass_record.pass_id if row.pass_record else ""),
                sanitize_csv_cell(row.student.full_name if row.student else ""),
                sanitize_csv_cell(row.student.roll_number if row.student else ""),
                sanitize_csv_cell(row.student.branch if row.student else ""),
                sanitize_csv_cell(row.queried_roll_number or ""),
                sanitize_csv_cell("YES" if row.id_card_confirmed else "NO"),
                sanitize_csv_cell(row.gate_staff.username if row.gate_staff else ""),
                sanitize_csv_cell(row.rejection_reason or ""),
            ]
        )

    record_audit_log(
        db,
        actor_user_id=admin.id,
        action="EXPORT_ENTRY_LOGS_CSV",
        entity_type="export",
        entity_id="entry_logs",
        details={"row_count": len(rows)},
        ip_address=get_client_ip(request),
        commit=True,
    )

    buffer.seek(0)
    filename = f"freshwave2026_entry_logs_{utc_now().strftime('%Y%m%d_%H%M%S')}.csv"
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
