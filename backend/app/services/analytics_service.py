from __future__ import annotations

from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.security import utc_now
from app.models.entry_log import EntryLog, VerificationMethod, VerificationResult
from app.models.pass_model import Pass, PassStatus
from app.models.student import Student
from app.models.user import User
from app.schemas.analytics import (
    BranchBreakdownItem,
    DashboardAnalyticsResponse,
    OperatorStatsResponse,
    RecentRegistrationItem,
)
from app.services.entry_service import serialize_entry_log
from app.services.settings_service import get_or_create_event_settings
from app.services.student_service import _select_current_pass


def get_admin_dashboard_analytics(db: Session) -> DashboardAnalyticsResponse:
    cfg = get_or_create_event_settings(db)

    total_registrations = int(db.scalar(select(func.count(Student.id))) or 0)
    total_checked_in = int(
        db.scalar(select(func.count(Pass.id)).where(Pass.status == PassStatus.USED.value)) or 0
    )
    active_passes = int(
        db.scalar(select(func.count(Pass.id)).where(Pass.status == PassStatus.ACTIVE.value)) or 0
    )
    revoked_passes = int(
        db.scalar(select(func.count(Pass.id)).where(Pass.status == PassStatus.REVOKED.value)) or 0
    )
    qr_check_ins = int(
        db.scalar(
            select(func.count(Pass.id)).where(
                Pass.status == PassStatus.USED.value,
                Pass.check_in_method == VerificationMethod.QR_SCAN.value,
            )
        )
        or 0
    )
    manual_check_ins = int(
        db.scalar(
            select(func.count(Pass.id)).where(
                Pass.status == PassStatus.USED.value,
                Pass.check_in_method == VerificationMethod.MANUAL_ROLL_NUMBER.value,
            )
        )
        or 0
    )
    failed_attempts = int(
        db.scalar(
            select(func.count(EntryLog.id)).where(EntryLog.result != VerificationResult.APPROVED.value)
        )
        or 0
    )

    # Branch breakdown
    students_with_passes = list(db.scalars(select(Student).options(joinedload(Student.passes))).unique().all())
    branch_map: dict[str, dict[str, int]] = defaultdict(lambda: {"registered": 0, "checked_in": 0})
    for st in students_with_passes:
        branch_map[st.branch]["registered"] += 1
        curr = _select_current_pass(list(st.passes))
        if curr is not None and curr.status == PassStatus.USED.value:
            branch_map[st.branch]["checked_in"] += 1

    branch_breakdown = [
        BranchBreakdownItem(branch=branch, registered=counts["registered"], checked_in=counts["checked_in"])
        for branch, counts in sorted(branch_map.items(), key=lambda item: (-item[1]["registered"], item[0]))
    ]

    # Recent registrations (visible records only)
    recent_st_rows = list(
        db.scalars(
            select(Student)
            .options(joinedload(Student.creator), joinedload(Student.passes))
            .where(Student.is_hidden == False)  # noqa: E712
            .order_by(Student.created_at.desc(), Student.id.desc())
            .limit(8)
        )
        .unique()
        .all()
    )
    recent_registrations = []
    for st in recent_st_rows:
        curr = _select_current_pass(list(st.passes))
        recent_registrations.append(
            RecentRegistrationItem(
                id=st.id,
                full_name=st.full_name,
                roll_number=st.roll_number,
                branch=st.branch,
                academic_year=st.academic_year,
                pass_id=curr.pass_id if curr else None,
                pass_status=curr.status if curr else None,
                registered_by=st.creator.username if st.creator else "unknown",
                created_at=st.created_at,
            )
        )

    # Recent entries
    recent_entry_rows = list(
        db.scalars(
            select(EntryLog)
            .options(
                joinedload(EntryLog.pass_record),
                joinedload(EntryLog.student),
                joinedload(EntryLog.gate_staff),
            )
            .order_by(EntryLog.scan_time.desc(), EntryLog.id.desc())
            .limit(10)
        ).all()
    )
    recent_entries = [serialize_entry_log(row) for row in recent_entry_rows]

    available_slots = max(0, int(cfg.registration_capacity) - total_registrations)
    pending_entries = max(0, total_registrations - total_checked_in)

    return DashboardAnalyticsResponse(
        total_registrations=total_registrations,
        total_checked_in=total_checked_in,
        pending_entries=pending_entries,
        revoked_passes=revoked_passes,
        active_passes=active_passes,
        registration_capacity=cfg.registration_capacity,
        available_slots=available_slots,
        registration_enabled=cfg.registration_enabled,
        qr_check_ins=qr_check_ins,
        manual_check_ins=manual_check_ins,
        failed_attempts=failed_attempts,
        branch_breakdown=branch_breakdown,
        recent_registrations=recent_registrations,
        recent_entries=recent_entries,
        generated_at=utc_now(),
    )


def get_operator_stats(db: Session, *, operator: User) -> OperatorStatsResponse:
    cfg = get_or_create_event_settings(db)
    total_registrations = int(db.scalar(select(func.count(Student.id))) or 0)
    my_registrations = int(
        db.scalar(select(func.count(Student.id)).where(Student.created_by == operator.id)) or 0
    )

    recent_st_rows = list(
        db.scalars(
            select(Student)
            .options(joinedload(Student.creator), joinedload(Student.passes))
            .where(Student.created_by == operator.id, Student.is_hidden == False)  # noqa: E712
            .order_by(Student.created_at.desc(), Student.id.desc())
            .limit(10)
        )
        .unique()
        .all()
    )
    recent_registrations = []
    for st in recent_st_rows:
        curr = _select_current_pass(list(st.passes))
        recent_registrations.append(
            RecentRegistrationItem(
                id=st.id,
                full_name=st.full_name,
                roll_number=st.roll_number,
                branch=st.branch,
                academic_year=st.academic_year,
                pass_id=curr.pass_id if curr else None,
                pass_status=curr.status if curr else None,
                registered_by=st.creator.username if st.creator else operator.username,
                created_at=st.created_at,
            )
        )

    return OperatorStatsResponse(
        total_registrations=total_registrations,
        my_registrations=my_registrations,
        registration_capacity=cfg.registration_capacity,
        available_slots=max(0, int(cfg.registration_capacity) - total_registrations),
        registration_enabled=cfg.registration_enabled,
        recent_registrations=recent_registrations,
    )
