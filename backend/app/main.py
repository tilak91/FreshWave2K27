from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    analytics,
    audit,
    auth,
    database_admin,
    entry,
    exports,
    health,
    passes,
    settings as settings_route,
    students,
    users,
)
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.services.settings_service import get_or_create_event_settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging(debug=settings.DEBUG)
    settings.validate_production_secrets()

    # In development/SQLite mode ensure tables exist automatically.
    # In production PostgreSQL use Alembic migrations (`alembic upgrade head`).
    if settings.DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)

    try:
        with SessionLocal() as db:
            get_or_create_event_settings(db)
    except Exception as exc:
        logger.warning("Could not initialize default event settings on startup: %s", exc)

    logger.info("FreshWave 2026 API started (env=%s)", settings.ENVIRONMENT)
    yield
    logger.info("FreshWave 2026 API shutting down")


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="Complete Event Registration, Digital Pass & QR/Manual Entry Management API for FreshWave 2026.",
        lifespan=lifespan,
        docs_url="/api/docs" if not settings.is_production else None,
        redoc_url="/api/redoc" if not settings.is_production else None,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
        expose_headers=["Content-Disposition", "Retry-After"],
    )

    @application.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @application.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        content = {"detail": exc.message, "code": exc.code}
        if exc.payload:
            content.update(exc.payload)
        return JSONResponse(status_code=exc.status_code, content=content)

    @application.exception_handler(RequestValidationError)
    async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        cleaned = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
            cleaned.append({"field": loc or "request", "message": err.get("msg", "Invalid value")})
        first_msg = cleaned[0]["message"] if cleaned else "Validation error."
        return JSONResponse(
            status_code=422,
            content={"detail": first_msg, "code": "VALIDATION_ERROR", "errors": cleaned},
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal server error occurred.", "code": "INTERNAL_ERROR"},
        )

    api_prefix = "/api"
    application.include_router(health.router, prefix=api_prefix)
    application.include_router(auth.router, prefix=api_prefix)
    application.include_router(users.router, prefix=api_prefix)
    application.include_router(students.router, prefix=api_prefix)
    application.include_router(passes.router, prefix=api_prefix)
    application.include_router(entry.router, prefix=api_prefix)
    application.include_router(settings_route.router, prefix=api_prefix)
    application.include_router(analytics.router, prefix=api_prefix)
    application.include_router(audit.router, prefix=api_prefix)
    application.include_router(exports.router, prefix=api_prefix)
    application.include_router(database_admin.router, prefix=api_prefix)

    return application


app = create_app()
