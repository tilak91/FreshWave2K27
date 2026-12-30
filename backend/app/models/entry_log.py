from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utc_now

if TYPE_CHECKING:
    from app.models.pass_model import Pass
    from app.models.student import Student
    from app.models.user import User


class VerificationMethod(str, enum.Enum):
    QR_SCAN = "QR_SCAN"
    MANUAL_ROLL_NUMBER = "MANUAL_ROLL_NUMBER"


class VerificationResult(str, enum.Enum):
    APPROVED = "APPROVED"
    ALREADY_CHECKED_IN = "ALREADY_CHECKED_IN"
    REVOKED = "REVOKED"
    INVALID_PASS = "INVALID_PASS"
    NOT_FOUND = "NOT_FOUND"
    REJECTED = "REJECTED"


class EntryLog(Base):
    __tablename__ = "entry_logs"
    __table_args__ = (
        CheckConstraint(
            "verification_method IN ('QR_SCAN', 'MANUAL_ROLL_NUMBER')",
            name="ck_entry_logs_valid_method",
        ),
        CheckConstraint(
            "result IN ('APPROVED', 'ALREADY_CHECKED_IN', 'REVOKED', 'INVALID_PASS', 'NOT_FOUND', 'REJECTED')",
            name="ck_entry_logs_valid_result",
        ),
        Index("ix_entry_logs_method_result", "verification_method", "result"),
        Index("ix_entry_logs_scan_time_desc", "scan_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pass_id: Mapped[int | None] = mapped_column(
        ForeignKey("passes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    student_id: Mapped[int | None] = mapped_column(
        ForeignKey("students.id", ondelete="SET NULL"), nullable=True, index=True
    )
    gate_staff_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    scan_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)
    verification_method: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    result: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    queried_roll_number: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    rejection_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    id_card_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    pass_record: Mapped["Pass | None"] = relationship("Pass", foreign_keys=[pass_id])
    student: Mapped["Student | None"] = relationship("Student", foreign_keys=[student_id])
    gate_staff: Mapped["User"] = relationship("User", foreign_keys=[gate_staff_id])
