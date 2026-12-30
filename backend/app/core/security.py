from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import settings

password_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,
    parallelism=2,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(plain_password: str) -> str:
    return password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, InvalidHashError, ValueError):
        return False


def create_access_token(subject: str, role: str, expires_minutes: int | None = None) -> tuple[str, int]:
    now = utc_now()
    ttl = expires_minutes if expires_minutes is not None else settings.ACCESS_TOKEN_EXPIRE_MINUTES
    expire = now + timedelta(minutes=ttl)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_hex(12),
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, ttl * 60


def decode_access_token(token: str) -> dict[str, Any]:
    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
        options={"require": ["sub", "role", "exp", "type"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type")
    return payload


def generate_qr_token() -> str:
    """Generate a cryptographically random opaque token with zero PII."""
    return f"FW26-{secrets.token_urlsafe(32)}"


def hash_qr_token(raw_token: str) -> str:
    """Compute keyed HMAC-SHA256 digest of a raw QR token. Raw tokens are never stored."""
    cleaned = raw_token.strip()
    return hmac.new(
        settings.QR_TOKEN_PEPPER.encode("utf-8"),
        cleaned.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_qr_token_hash(raw_token: str, expected_hash: str) -> bool:
    actual = hash_qr_token(raw_token)
    return hmac.compare_digest(actual, expected_hash)


def normalize_roll_number(roll_number: str) -> str:
    """Normalize roll number: uppercase, remove spaces, hyphens, slashes, and underscores."""
    if not roll_number:
        return ""
    upper = roll_number.strip().upper()
    return re.sub(r"[\s\-_/]+", "", upper)


def generate_pass_code() -> str:
    """Generate a human-readable unique pass identifier (non-secret display ID)."""
    alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    part1 = "".join(secrets.choice(alphabet) for _ in range(4))
    part2 = "".join(secrets.choice(alphabet) for _ in range(4))
    return f"FW26-{part1}-{part2}"


def generate_student_uid() -> str:
    """Generate a human-readable unique student identifier."""
    return f"STU-{secrets.token_hex(4).upper()}"


def sanitize_csv_cell(value: Any) -> str:
    """Neutralize spreadsheet formula injection when exporting CSV."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text
