from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.security import utc_now


class EventSettings(Base):
    __tablename__ = "event_settings"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_event_settings_singleton"),
        CheckConstraint("registration_capacity >= 0", name="ck_event_settings_capacity_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    event_name: Mapped[str] = mapped_column(String(120), nullable=False, default="FRESHWAVE 2026")
    tagline: Mapped[str] = mapped_column(
        String(200), nullable=False, default="THE ULTIMATE FRESHERS EXPERIENCE"
    )
    event_date: Mapped[str] = mapped_column(String(80), nullable=False, default="2026-12-31 18:00")
    college_name: Mapped[str] = mapped_column(
        String(150), nullable=False, default="FreshWave Institute of Technology"
    )
    venue: Mapped[str] = mapped_column(String(200), nullable=False, default="Main Auditorium & Campus Arena")
    pass_category: Mapped[str] = mapped_column(String(64), nullable=False, default="FRESHERS PASS")
    registration_capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=500)
    registration_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    branding_settings: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=lambda: {
            "primary_color": "#A855F7",
            "secondary_color": "#3B82F6",
            "accent_color": "#06B6D4",
            "logo_url": "",
            "pass_footer": "Valid physical College ID card mandatory for entry. Non-transferable.",
        },
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
