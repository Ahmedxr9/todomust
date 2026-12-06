from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.models.user import User
from app.schemas.monitoring import MetricsOut
from app.services import metrics as metrics_service
from app.services.analytics import range_bounds

router = APIRouter(prefix="/admin/metrics", tags=["admin-metrics"])


@router.get("", response_model=MetricsOut)
async def metrics(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> MetricsOut:
    range_bounds(from_date, to_date)
    return await metrics_service.metrics(db, from_date, to_date)
