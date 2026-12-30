from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PassSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pass_id: str
    category: str
    status: str
    checked_in_at: datetime | None = None
    check_in_method: str | None = None
    checked_in_by_username: str | None = None
    revocation_reason: str | None = None
    created_at: datetime
    revoked_at: datetime | None = None


class IssuedPassResponse(PassSummary):
    """Returned ONCE when a pass is created or replaced. Raw qr_token is NEVER stored in DB."""

    qr_token: str
    notice: str = (
        "Save, download, or print this pass now. For security, the raw QR token is never stored on the server."
    )


class PassPdfRequest(BaseModel):
    qr_token: str = Field(..., min_length=10, max_length=256)


class PassRevokeRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=255)


class PassReplaceRequest(BaseModel):
    reason: str = Field(default="Admin-authorized replacement pass", min_length=3, max_length=255)
    category: str | None = Field(default=None, max_length=64)
