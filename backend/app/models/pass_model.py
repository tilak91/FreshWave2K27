from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utc_now

if TYPE_CHECKING:
    from app.models.student import Student
    from app.models.user import User


class PassStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    USED = "USED"
    REVOKED = "REVOKED"


class Pass(Base):
    __tablename__ = "passes"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ACTIVE', 'USED', 'REVOKED')",
            name="ck_passes_valid_status",
        ),
        CheckConstraint(
            "check_in_method IS NULL OR check_in_method IN ('QR_SCAN', 'MANUAL_ROLL_NUMBER')",
            name="ck_passes_valid_check_in_method",
        ),
        # Enforces at most one ACTIVE pass per student at the database level
        Index(
            "uq_passes_one_active_per_student",
            "student_id",
            unique=True,
            postgresql_where=text("status = 'ACTIVE'"),
            sqlite_where=text("status = 'ACTIVE'"),
        ),
        Index("ix_passes_status_created", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pass_id: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    qr_token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="FRESHERS PASS")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default=PassStatus.ACTIVE.value, index=True)

    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    checked_in_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    check_in_method: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)

    replaced_by_pass_id: Mapped[int | None] = mapped_column(
        ForeignKey("passes.id", ondelete="SET NULL"), nullable=True
    )
    revocation_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    student: Mapped["Student"] = relationship("Student", back_populates="passes")
    checked_in_staff: Mapped["User | None"] = relationship("User", foreign_keys=[checked_in_by])
    issuer: Mapped["User | None"] = relationship("User", foreign_keys=[created_by])
