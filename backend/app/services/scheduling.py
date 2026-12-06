from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.i18n import APIError
from app.models.task import PlannedSession
from app.models.user import User
from app.schemas.sessions import (
    SessionConflict,
    SessionCreate,
    SessionOut,
    SessionUpdate,
)
from app.services import notifications as notification_service
from app.services.tasks import get_owned_task


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


async def _find_conflicts(
    db: AsyncSession,
    user_id: uuid.UUID,
    start_at: datetime,
    end_at: datetime,
    exclude_id: uuid.UUID | None = None,
) -> list[PlannedSession]:
    conditions = [
        PlannedSession.user_id == user_id,
        PlannedSession.start_at < end_at,
        PlannedSession.end_at > start_at,
    ]
    if exclude_id is not None:
        conditions.append(PlannedSession.id != exclude_id)
    result = await db.execute(
        select(PlannedSession)
        .where(*conditions)
        .options(selectinload(PlannedSession.task))
        .order_by(PlannedSession.start_at)
    )
    return list(result.scalars().all())


def _conflict_out(session: PlannedSession) -> SessionConflict:
    return SessionConflict(
        session_id=session.id,
        task_title=session.task.title if session.task is not None else "",
        start_at=session.start_at,
        end_at=session.end_at,
    )


def serialize_session(
    session: PlannedSession, conflicts: list[PlannedSession] | None = None
) -> SessionOut:
    return SessionOut(
        id=session.id,
        task_id=session.task_id,
        task_title=session.task.title if session.task is not None else "",
        category=session.task.category if session.task is not None else "study",
        start_at=session.start_at,
        end_at=session.end_at,
        actual_minutes=session.actual_minutes,
        status=session.status,
        overlaps=[_conflict_out(item) for item in (conflicts or [])],
    )


async def create_session(
    db: AsyncSession, user: User, task_id: uuid.UUID, data: SessionCreate
) -> tuple[PlannedSession, list[PlannedSession]]:
    task = await get_owned_task(db, user.id, task_id)
    session = PlannedSession(
        user_id=user.id,
        task_id=task.id,
        start_at=data.start_at,
        end_at=data.end_at,
        status="PLANNED",
    )
    session.task = task
    db.add(session)
    await db.flush()
    await notification_service.schedule_reminder(db, session, task.title)
    conflicts = await _find_conflicts(
        db, user.id, data.start_at, data.end_at, exclude_id=session.id
    )
    return session, conflicts


async def get_owned_session(
    db: AsyncSession, user_id: uuid.UUID, session_id: uuid.UUID
) -> PlannedSession:
    result = await db.execute(
        select(PlannedSession)
        .where(PlannedSession.id == session_id)
        .options(selectinload(PlannedSession.task))
    )
    session = result.scalar_one_or_none()
    if session is None or session.user_id != user_id:
        raise APIError(404, "error.not_found")
    return session


async def update_session(
    db: AsyncSession,
    session: PlannedSession,
    data: SessionUpdate,
) -> tuple[PlannedSession, list[PlannedSession]]:
    payload = data.model_dump(exclude_unset=True)
    new_start = payload.get("start_at") or session.start_at
    new_end = payload.get("end_at") or session.end_at
    if _aware(new_end) <= _aware(new_start):
        raise APIError(400, "error.invalid_range")

    session.start_at = new_start
    session.end_at = new_end
    if payload.get("status") is not None:
        session.status = payload["status"]
    if "actual_minutes" in payload:
        session.actual_minutes = payload["actual_minutes"]

    await db.flush()
    if "start_at" in payload:
        await notification_service.schedule_reminder(
            db, session, session.task.title if session.task is not None else ""
        )
    conflicts = await _find_conflicts(
        db, session.user_id, new_start, new_end, exclude_id=session.id
    )
    return session, conflicts


async def delete_session(db: AsyncSession, session: PlannedSession) -> None:
    await notification_service.cancel_reminder(db, session.id)
    await db.delete(session)
    await db.flush()


async def list_schedule(
    db: AsyncSession, user_id: uuid.UUID, from_at: datetime, to_at: datetime
) -> list[PlannedSession]:
    result = await db.execute(
        select(PlannedSession)
        .where(
            PlannedSession.user_id == user_id,
            PlannedSession.start_at < to_at,
            PlannedSession.end_at > from_at,
        )
        .options(selectinload(PlannedSession.task))
        .order_by(PlannedSession.start_at)
    )
    return list(result.scalars().all())
