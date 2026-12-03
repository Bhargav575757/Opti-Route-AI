from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.schemas.usage import (
    UsageLimitsConfig,
    UsageSummaryResponse,
    UsageHistoryResponse,
)
from app.services.usage_service import usage_service

router = APIRouter()


@router.get("/usage/summary", response_model=UsageSummaryResponse)
async def get_usage_summary(
    view: str = Query("daily", description="daily, monthly, or yearly"),
    date: Optional[str] = Query(None, description="YYYY-MM-DD (Asia/Kolkata)"),
    month: Optional[str] = Query(None, description="YYYY-MM (Asia/Kolkata)"),
    year: Optional[str] = Query(None, description="YYYY (Asia/Kolkata)"),
    sort_by: str = Query("highest_usage", description="highest_usage, most_requests, or highest_cost"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return usage_service.get_summary(
        db=db,
        user_id=current_user.id,
        view=view,
        selected_date=date,
        selected_month=month,
        selected_year=year,
        sort_by=sort_by,
    )


@router.get("/usage/limits", response_model=UsageLimitsConfig)
async def get_usage_limits(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = usage_service.get_or_create_limits(db, current_user.id)
    return UsageLimitsConfig(
        daily_limit_inr=row.daily_limit_inr,
        monthly_limit_inr=row.monthly_limit_inr,
        yearly_limit_inr=row.yearly_limit_inr,
        exhaustion_action=row.exhaustion_action or "warn",
    )


@router.put("/usage/limits", response_model=UsageLimitsConfig)
async def update_usage_limits(
    payload: UsageLimitsConfig,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = usage_service.update_limits(db, current_user.id, payload)
    return UsageLimitsConfig(
        daily_limit_inr=row.daily_limit_inr,
        monthly_limit_inr=row.monthly_limit_inr,
        yearly_limit_inr=row.yearly_limit_inr,
        exhaustion_action=row.exhaustion_action or "warn",
    )


@router.get("/usage/history", response_model=UsageHistoryResponse)
async def get_usage_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(15, ge=1, le=100),
    search: Optional[str] = Query(None),
    provider: Optional[str] = Query(None),
    complexity: Optional[str] = Query(None),
    cache_status: Optional[str] = Query(None, description="all, hit, or miss"),
    status: Optional[str] = Query(None, description="all, success, or failed"),
    start_date: Optional[str] = Query(None, description="YYYY-MM-DD (Asia/Kolkata)"),
    end_date: Optional[str] = Query(None, description="YYYY-MM-DD (Asia/Kolkata)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return usage_service.get_history(
        db=db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        search=search,
        provider=provider,
        complexity=complexity,
        cache_status=cache_status,
        status=status,
        start_date=start_date,
        end_date=end_date,
    )
