from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.security import normalize_roll_number
from app.schemas.pass_schema import IssuedPassResponse, PassSummary

PaymentMode = Literal["Cash", "Online"]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email(value: str) -> str:
    cleaned = value.strip().lower()
    if len(cleaned) > 254 or not EMAIL_RE.match(cleaned):
        raise ValueError("Enter a valid email address.")
    return cleaned


class StudentCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=254)
    roll_number: str = Field(..., min_length=2, max_length=64)
    mobile_number: str = Field(..., min_length=10, max_length=20)
    branch: str = Field(..., min_length=2, max_length=80)
    academic_year: str = Field(..., min_length=2, max_length=32)
    payment_mode: PaymentMode

    @field_validator("email")
    @classmethod
    def validate_email_field(cls, value: str) -> str:
        return _validate_email(value)

    @field_validator("full_name", "branch", "academic_year")
    @classmethod
    def clean_text(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Field must contain at least 2 valid characters.")
        return cleaned

    @field_validator("roll_number")
    @classmethod
    def validate_roll(cls, value: str) -> str:
        cleaned = value.strip().upper()
        norm = normalize_roll_number(cleaned)
        if len(norm) < 2:
            raise ValueError("Roll number must contain at least 2 alphanumeric characters.")
        return cleaned

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile(cls, value: str) -> str:
        digits = re.sub(r"[^\d+]", "", value.strip())
        only_digits = re.sub(r"\D", "", digits)
        if len(only_digits) < 10 or len(only_digits) > 15:
            raise ValueError("Enter a valid mobile number (10-15 digits).")
        return digits


class StudentUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    email: str | None = Field(default=None, min_length=5, max_length=254)
    roll_number: str | None = Field(default=None, min_length=2, max_length=64)
    mobile_number: str | None = Field(default=None, min_length=10, max_length=20)
    branch: str | None = Field(default=None, min_length=2, max_length=80)
    academic_year: str | None = Field(default=None, min_length=2, max_length=32)
    payment_mode: PaymentMode | None = None

    @field_validator("email")
    @classmethod
    def validate_optional_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_email(value)

    @field_validator("full_name", "branch", "academic_year")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Field must contain at least 2 valid characters.")
        return cleaned

    @field_validator("roll_number")
    @classmethod
    def validate_optional_roll(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        if len(normalize_roll_number(cleaned)) < 2:
            raise ValueError("Roll number must contain at least 2 alphanumeric characters.")
        return cleaned

    @field_validator("mobile_number")
    @classmethod
    def validate_optional_mobile(cls, value: str | None) -> str | None:
        if value is None:
            return None
        digits = re.sub(r"[^\d+]", "", value.strip())
        only_digits = re.sub(r"\D", "", digits)
        if len(only_digits) < 10 or len(only_digits) > 15:
            raise ValueError("Enter a valid mobile number (10-15 digits).")
        return digits


class StudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_uid: str
    full_name: str
    email: str | None = None
    roll_number: str
    normalized_roll_number: str
    mobile_number: str
    branch: str
    academic_year: str
    payment_mode: str = "Cash"
    is_hidden: bool = False
    created_by: int
    created_by_username: str | None = None
    created_at: datetime
    updated_at: datetime
    current_pass: PassSummary | None = None
    pass_count: int = 0


class StudentRegistrationResponse(BaseModel):
    student: StudentResponse
    pass_info: IssuedPassResponse
    remaining_capacity: int
    email_sent: bool = False
    email_message: str | None = None


class StudentListResponse(BaseModel):
    items: list[StudentResponse]
    total: int
    page: int
    page_size: int
