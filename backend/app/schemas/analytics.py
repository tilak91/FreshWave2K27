from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.schemas.entry import EntryLogItem


class RecentRegistrationItem(BaseModel):
    id: int
    full_name: str
    roll_number: str
    branch: str
    academic_year: str
    pass_id: str | None = None
    pass_status: str | None = None
    registered_by: str
    created_at: datetime


class BranchBreakdownItem(BaseModel):
    branch: str
    registered: int
    checked_in: int


class DashboardAnalyticsResponse(BaseModel):
    total_registrations: int
    total_checked_in: int
    pending_entries: int
    revoked_passes: int
    active_passes: int
    registration_capacity: int
    available_slots: int
    registration_enabled: bool
    qr_check_ins: int
    manual_check_ins: int
    failed_attempts: int
    branch_breakdown: list[BranchBreakdownItem]
    recent_registrations: list[RecentRegistrationItem]
    recent_entries: list[EntryLogItem]
    generated_at: datetime


class OperatorStatsResponse(BaseModel):
    total_registrations: int
    my_registrations: int
    registration_capacity: int
    available_slots: int
    registration_enabled: bool
    recent_registrations: list[RecentRegistrationItem]


class AuditLogItem(BaseModel):
    id: int
    actor_user_id: int | None = None
    actor_username: str | None = None
    action: str
    entity_type: str
    entity_id: str | None = None
    details: dict[str, Any]
    ip_address: str | None = None
    created_at: datetime


class AuditLogListResponse(BaseModel):
    items: list[AuditLogItem]
    total: int
    page: int
    page_size: int
