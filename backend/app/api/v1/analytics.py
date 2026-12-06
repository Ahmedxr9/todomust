from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.analytics import CategoryOut, SummaryOut, TimeOut, TrendOut
from app.services import analytics as analytics_service

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary", response_model=SummaryOut)
async def summary(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SummaryOut:
    return await analytics_service.summary(db, user.id)


@router.get("/trend", response_model=TrendOut)
async def trend(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TrendOut:
    return await analytics_service.completion_trend(db, user.id, from_date, to_date)


@router.get("/categories", response_model=CategoryOut)
async def categories(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CategoryOut:
    return await analytics_service.category_distribution(
        db, user.id, from_date, to_date
    )


@router.get("/time", response_model=TimeOut)
async def time(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TimeOut:
    return await analytics_service.planned_vs_actual(db, user.id, from_date, to_date)
