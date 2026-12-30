from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.user import User, UserRole
from app.schemas.analytics import DashboardAnalyticsResponse, OperatorStatsResponse
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardAnalyticsResponse)
def get_dashboard_analytics(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> DashboardAnalyticsResponse:
    return analytics_service.get_admin_dashboard_analytics(db)


@router.get("/operator", response_model=OperatorStatsResponse)
def get_operator_stats(
    db: Session = Depends(get_db),
    operator: User = Depends(require_roles(UserRole.ADMIN, UserRole.REGISTRATION_OPERATOR)),
) -> OperatorStatsResponse:
    return analytics_service.get_operator_stats(db, operator=operator)
