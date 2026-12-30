from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utc_now

if TYPE_CHECKING:
    from app.models.pass_model import Pass
    from app.models.user import User


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint(
            "payment_mode IN ('Cash', 'Online')",
            name="ck_students_valid_payment_mode",
        ),
        Index("ix_students_branch_year", "branch", "academic_year"),
        Index("ix_students_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_uid: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    email: Mapped[str | None] = mapped_column(String(254), nullable=True, index=True)
    roll_number: Mapped[str] = mapped_column(String(64), nullable=False)
    normalized_roll_number: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    mobile_number: Mapped[str] = mapped_column(String(20), nullable=False)
    branch: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    academic_year: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    payment_mode: Mapped[str] = mapped_column(String(16), nullable=False, default="Cash", server_default="Cash")
    is_hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=false(), index=True)
    hidden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    creator: Mapped["User"] = relationship("User", foreign_keys=[created_by])
    passes: Mapped[list["Pass"]] = relationship("Pass", back_populates="student", order_by="desc(Pass.id)")
