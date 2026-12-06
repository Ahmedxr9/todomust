from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.models.audit import AuditLog
from app.models.user import User
from app.schemas.audit import AuditOut
from app.schemas.common import Page

router = APIRouter(prefix="/admin/audit", tags=["admin-audit"])


@router.get("", response_model=Page[AuditOut])
async def list_audit(
    actor_id: uuid.UUID | None = None,
    action: str | None = None,
    from_at: datetime | None = Query(default=None, alias="from"),
    to_at: datetime | None = Query(default=None, alias="to"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Page[AuditOut]:
    conditions = []
    if actor_id is not None:
        conditions.append(AuditLog.actor_id == actor_id)
    if action:
        conditions.append(AuditLog.action == action)
    if from_at is not None:
        conditions.append(AuditLog.created_at >= from_at)
    if to_at is not None:
        conditions.append(AuditLog.created_at <= to_at)

    base = select(AuditLog)
    if conditions:
        base = base.where(*conditions)
    total = await db.scalar(select(func.count()).select_from(base.subquery()))
    result = await db.execute(
        base.order_by(AuditLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return Page[AuditOut](
        items=[AuditOut.model_validate(item) for item in result.scalars().all()],
        total=int(total or 0),
        page=page,
        page_size=page_size,
    )
