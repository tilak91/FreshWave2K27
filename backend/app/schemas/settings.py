from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class BrandingSettings(BaseModel):
    primary_color: str = Field(default="#A855F7", max_length=32)
    secondary_color: str = Field(default="#3B82F6", max_length=32)
    accent_color: str = Field(default="#06B6D4", max_length=32)
    logo_url: str = Field(default="", max_length=500)
    pass_footer: str = Field(
        default="Valid physical College ID card mandatory for entry. Non-transferable.",
        max_length=240,
    )


class EventSettingsUpdateRequest(BaseModel):
    event_name: str = Field(..., min_length=2, max_length=120)
    tagline: str = Field(..., min_length=2, max_length=200)
    event_date: str = Field(..., min_length=2, max_length=80)
    college_name: str = Field(..., min_length=2, max_length=150)
    venue: str = Field(..., min_length=2, max_length=200)
    pass_category: str = Field(..., min_length=2, max_length=64)
    registration_capacity: int = Field(..., ge=0, le=100000)
    registration_enabled: bool = True
    branding_settings: BrandingSettings | None = None


class EventSettingsPublicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_name: str
    tagline: str
    event_date: str
    college_name: str
    venue: str
    pass_category: str
    registration_enabled: bool
    branding_settings: dict[str, Any]
    updated_at: datetime


class EventSettingsResponse(EventSettingsPublicResponse):
    id: int
    registration_capacity: int
    current_registrations: int = 0
    available_slots: int = 0
