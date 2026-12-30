from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class QRVerifyRequest(BaseModel):
    qr_token: str = Field(..., min_length=4, max_length=256)


class ManualLookupRequest(BaseModel):
    roll_number: str = Field(..., min_length=2, max_length=64)


class ManualConfirmRequest(BaseModel):
    roll_number: str = Field(..., min_length=2, max_length=64)
    id_card_confirmed: bool = Field(..., description="Gate staff must confirm physical College ID matches student.")


class VerifiedStudentBrief(BaseModel):
    full_name: str
    roll_number: str
    branch: str
    academic_year: str


class VerifiedPassBrief(BaseModel):
    pass_id: str
    category: str
    status: str
    checked_in_at: datetime | None = None
    check_in_method: str | None = None


class ManualLookupResponse(BaseModel):
    found: bool
    eligible_for_entry: bool
    result: str
    message: str
    student: VerifiedStudentBrief | None = None
    pass_info: VerifiedPassBrief | None = None
    checked_in_at: datetime | None = None


class EntryVerificationResponse(BaseModel):
    approved: bool
    result: str
    verification_method: str
    message: str
    student: VerifiedStudentBrief | None = None
    pass_info: VerifiedPassBrief | None = None
    checked_in_at: datetime | None = None
    timestamp: datetime


class EntryLogItem(BaseModel):
    id: int
    pass_id: str | None = None
    student_name: str | None = None
    roll_number: str | None = None
    branch: str | None = None
    queried_roll_number: str | None = None
    gate_staff_id: int
    gate_staff_username: str
    scan_time: datetime
    verification_method: str
    result: str
    rejection_reason: str | None = None
    id_card_confirmed: bool


class EntryLogListResponse(BaseModel):
    items: list[EntryLogItem]
    total: int
    page: int
    page_size: int
