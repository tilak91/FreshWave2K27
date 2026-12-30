from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    APP_NAME: str = "FreshWave 2026 API"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    DATABASE_URL: str = "sqlite:///./freshwave_dev.db"

    SECRET_KEY: str = "dev-insecure-secret-key-change-in-production-32bytes"
    QR_TOKEN_PEPPER: str = "dev-insecure-qr-pepper-change-in-production-32bytes"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    RATE_LIMIT_LOGIN_MAX: int = 10
    RATE_LIMIT_LOGIN_WINDOW_SECONDS: int = 60
    RATE_LIMIT_MANUAL_LOOKUP_MAX: int = 20
    RATE_LIMIT_MANUAL_LOOKUP_WINDOW_SECONDS: int = 60
    RATE_LIMIT_VERIFY_MAX: int = 60
    RATE_LIMIT_VERIFY_WINDOW_SECONDS: int = 60

    DEFAULT_EVENT_NAME: str = "FRESHWAVE 2026"
    DEFAULT_EVENT_TAGLINE: str = "THE ULTIMATE FRESHERS EXPERIENCE"
    DEFAULT_COLLEGE_NAME: str = "FreshWave Institute of Technology"
    DEFAULT_EVENT_DATE: str = "2026-12-31 18:00"
    DEFAULT_EVENT_VENUE: str = "Main Auditorium & Campus Arena"
    DEFAULT_PASS_CATEGORY: str = "FRESHERS PASS"
    DEFAULT_REGISTRATION_CAPACITY: int = 500

    # Gmail SMTP configuration (credentials read from .env only)
    SMTP_ENABLED: bool = True
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USE_TLS: bool = True
    SMTP_USERNAME: str = "noteworthynotes24@gmail.com"
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noteworthynotes24@gmail.com"
    SMTP_FROM_NAME: str = "FreshWave 2026"
    SMTP_TIMEOUT_SECONDS: int = 20

    # Optional legacy/alternative env var names supported as fallbacks
    MAIL_ENABLED: bool | None = None
    MAIL_SERVER: str | None = None
    MAIL_PORT: int | None = None
    MAIL_USERNAME: str | None = None
    MAIL_FROM: str | None = None
    MAIL_APP_PASSWORD: str | None = None

    @model_validator(mode="after")
    def apply_mail_env_aliases(self) -> "Settings":
        if not self.SMTP_PASSWORD and self.MAIL_APP_PASSWORD:
            self.SMTP_PASSWORD = self.MAIL_APP_PASSWORD
        if self.SMTP_PASSWORD:
            # Gmail App Passwords are often copied with spaces; SMTP login expects no spaces
            self.SMTP_PASSWORD = self.SMTP_PASSWORD.replace(" ", "").strip()
        if self.MAIL_ENABLED is not None and "SMTP_ENABLED" not in self.model_fields_set:
            self.SMTP_ENABLED = self.MAIL_ENABLED
        if self.MAIL_SERVER and "SMTP_HOST" not in self.model_fields_set:
            self.SMTP_HOST = self.MAIL_SERVER.strip()
        if self.MAIL_PORT is not None and "SMTP_PORT" not in self.model_fields_set:
            self.SMTP_PORT = self.MAIL_PORT
        if self.MAIL_USERNAME and "SMTP_USERNAME" not in self.model_fields_set:
            self.SMTP_USERNAME = self.MAIL_USERNAME.strip()
        if self.MAIL_FROM and "SMTP_FROM_EMAIL" not in self.model_fields_set:
            self.SMTP_FROM_EMAIL = self.MAIL_FROM.strip()
        return self

    @field_validator("DATABASE_URL")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        # Neon/Render sometimes provide postgres:// or postgresql:// without psycopg3 driver
        if value.startswith("postgres://"):
            return "postgresql+psycopg://" + value[len("postgres://") :]
        if value.startswith("postgresql://") and "+psycopg" not in value:
            return "postgresql+psycopg://" + value[len("postgresql://") :]
        return value

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins or ["http://localhost:5173"]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    def validate_production_secrets(self) -> None:
        if not self.is_production:
            return
        if "dev-insecure" in self.SECRET_KEY or "change-this" in self.SECRET_KEY or len(self.SECRET_KEY) < 32:
            raise RuntimeError("SECRET_KEY must be set to a secure random string (>= 32 chars) in production.")
        if "dev-insecure" in self.QR_TOKEN_PEPPER or "change-this" in self.QR_TOKEN_PEPPER or len(self.QR_TOKEN_PEPPER) < 24:
            raise RuntimeError("QR_TOKEN_PEPPER must be set to a secure random string (>= 24 chars) in production.")
        if "*" in self.cors_origins_list:
            raise RuntimeError("Wildcard CORS_ORIGINS is not permitted in production.")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
