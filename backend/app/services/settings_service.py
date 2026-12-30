from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.event_settings import EventSettings
from app.models.student import Student
from app.schemas.settings import EventSettingsResponse, EventSettingsUpdateRequest
from app.services.audit_service import record_audit_log


def get_or_create_event_settings(db: Session, *, for_update: bool = False) -> EventSettings:
    stmt = select(EventSettings).where(EventSettings.id == 1)
    if for_update and db.bind is not None and db.bind.dialect.name == "postgresql":
        stmt = stmt.with_for_update()

    event_cfg = db.scalar(stmt)
    if event_cfg is None:
        event_cfg = EventSettings(
            id=1,
            event_name=settings.DEFAULT_EVENT_NAME,
            tagline=settings.DEFAULT_EVENT_TAGLINE,
            event_date=settings.DEFAULT_EVENT_DATE,
            college_name=settings.DEFAULT_COLLEGE_NAME,
            venue=settings.DEFAULT_EVENT_VENUE,
            pass_category=settings.DEFAULT_PASS_CATEGORY,
            registration_capacity=settings.DEFAULT_REGISTRATION_CAPACITY,
            registration_enabled=True,
            branding_settings={
                "primary_color": "#A855F7",
                "secondary_color": "#3B82F6",
                "accent_color": "#06B6D4",
                "logo_url": "",
                "pass_footer": "Valid physical College ID card mandatory for entry. Non-transferable.",
            },
        )
        db.add(event_cfg)
        db.commit()
        db.refresh(event_cfg)
        if for_update and db.bind is not None and db.bind.dialect.name == "postgresql":
            event_cfg = db.scalar(select(EventSettings).where(EventSettings.id == 1).with_for_update())
            assert event_cfg is not None
    return event_cfg


def build_event_settings_response(db: Session, cfg: EventSettings) -> EventSettingsResponse:
    total = int(db.scalar(select(func.count(Student.id))) or 0)
    available = max(0, int(cfg.registration_capacity) - total)
    return EventSettingsResponse(
        id=cfg.id,
        event_name=cfg.event_name,
        tagline=cfg.tagline,
        event_date=cfg.event_date,
        college_name=cfg.college_name,
        venue=cfg.venue,
        pass_category=cfg.pass_category,
        registration_capacity=cfg.registration_capacity,
        registration_enabled=cfg.registration_enabled,
        branding_settings=cfg.branding_settings or {},
        updated_at=cfg.updated_at,
        current_registrations=total,
        available_slots=available,
    )


def update_event_settings(
    db: Session,
    *,
    data: EventSettingsUpdateRequest,
    actor_user_id: int,
    ip_address: str | None = None,
) -> EventSettingsResponse:
    cfg = get_or_create_event_settings(db, for_update=True)

    changed: dict[str, object] = {}
    for field in (
        "event_name",
        "tagline",
        "event_date",
        "college_name",
        "venue",
        "pass_category",
        "registration_capacity",
        "registration_enabled",
    ):
        new_val = getattr(data, field)
        old_val = getattr(cfg, field)
        if new_val != old_val:
            changed[field] = {"from": old_val, "to": new_val}
            setattr(cfg, field, new_val)

    if data.branding_settings is not None:
        branding_dict = data.branding_settings.model_dump()
        if branding_dict != (cfg.branding_settings or {}):
            changed["branding_settings"] = branding_dict
            cfg.branding_settings = branding_dict

    record_audit_log(
        db,
        actor_user_id=actor_user_id,
        action="EVENT_SETTINGS_UPDATED",
        entity_type="event_settings",
        entity_id=1,
        details={"changes": changed},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(cfg)
    return build_event_settings_response(db, cfg)
