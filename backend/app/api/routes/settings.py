from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, require_roles
from app.core.database import get_db
from app.models.user import User, UserRole
from app.schemas.settings import (
    EventSettingsPublicResponse,
    EventSettingsResponse,
    EventSettingsUpdateRequest,
)
from app.services import settings_service

router = APIRouter(prefix="/settings", tags=["Event Settings"])


@router.get("/public", response_model=EventSettingsPublicResponse)
def get_public_event_settings(db: Session = Depends(get_db)) -> EventSettingsPublicResponse:
    cfg = settings_service.get_or_create_event_settings(db)
    return EventSettingsPublicResponse.model_validate(cfg)


@router.get("", response_model=EventSettingsResponse)
def get_event_settings(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> EventSettingsResponse:
    cfg = settings_service.get_or_create_event_settings(db)
    return settings_service.build_event_settings_response(db, cfg)


@router.put("", response_model=EventSettingsResponse)
def update_event_settings(
    payload: EventSettingsUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> EventSettingsResponse:
    return settings_service.update_event_settings(
        db,
        data=payload,
        actor_user_id=admin.id,
        ip_address=get_client_ip(request),
    )
