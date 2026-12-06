from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.i18n import APIError
from app.models.reports import Report
from app.models.user import User
from app.schemas.common import Page
from app.schemas.reports import ReportOut
from app.services import audit as audit_service
from app.services import reports as report_service
from app.services.analytics import range_bounds

router = APIRouter(prefix="/reports", tags=["reports"])

CSV_MEDIA_TYPE = "text/csv; charset=utf-8"


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


async def _target_user(
    db: AsyncSession, requester: User, requested_id: uuid.UUID | None
) -> User:
    if requested_id is None or requested_id == requester.id:
        return requester
    if requester.role != "ADMIN":
        raise APIError(404, "error.not_found")
    target = await db.get(User, requested_id)
    if target is None:
        raise APIError(404, "error.not_found")
    return target


async def _export(
    db: AsyncSession,
    requester: User,
    target: User,
    report_type: str,
    from_date: date,
    to_date: date,
    content: bytes,
) -> Response:
    await report_service.record_export(
        db,
        requester=requester,
        target_user_id=target.id,
        report_type=report_type,
        from_date=from_date,
        to_date=to_date,
        locale=requester.locale,
    )
    await db.commit()
    filename = f"todomust-{report_type.lower()}-{from_date}-{to_date}.csv"
    return Response(
        content=content,
        media_type=CSV_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


async def _audit_admin_export(
    db: AsyncSession,
    request: Request,
    actor: User,
    target: User,
) -> None:
    if target.id == actor.id:
        return
    await audit_service.record(
        db,
        actor=actor,
        action="user.data_export",
        entity="user",
        entity_id=target.id,
        ip=_ip(request),
    )


@router.get("/tasks")
async def export_tasks(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    user_id: uuid.UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    range_bounds(from_date, to_date)
    target = await _target_user(db, user, user_id)
    content = await report_service.tasks_csv(
        db, target.id, from_date, to_date, user.locale
    )
    await _audit_admin_export(db, request, user, target)
    return await _export(db, user, target, "TASKS", from_date, to_date, content)


@router.get("/sessions")
async def export_sessions(
    request: Request,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    user_id: uuid.UUID | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    range_bounds(from_date, to_date)
    target = await _target_user(db, user, user_id)
    content = await report_service.sessions_csv(
        db, target.id, from_date, to_date, user.locale
    )
    await _audit_admin_export(db, request, user, target)
    return await _export(db, user, target, "SESSIONS", from_date, to_date, content)


@router.get("/history", response_model=Page[ReportOut])
async def history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Page[ReportOut]:
    conditions = [Report.requester_id == user.id]
    total = await db.scalar(select(func.count(Report.id)).where(*conditions))
    rows = await db.execute(
        select(Report)
        .where(*conditions)
        .order_by(Report.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return Page[ReportOut](
        items=[ReportOut.model_validate(item) for item in rows.scalars()],
        total=int(total or 0),
        page=page,
        page_size=page_size,
    )
