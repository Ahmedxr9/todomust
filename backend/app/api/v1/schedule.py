from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.i18n import APIError
from app.models.user import User
from app.schemas.sessions import (
    ScheduleOut,
    SessionCreate,
    SessionOut,
    SessionUpdate,
)
from app.services import scheduling as schedule_service

router = APIRouter(tags=["schedule"])


@router.post(
    "/tasks/{task_id}/sessions", response_model=SessionOut, status_code=201
)
async def create_session(
    task_id: uuid.UUID,
    payload: SessionCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SessionOut:
    session, conflicts = await schedule_service.create_session(db, user, task_id, payload)
    await db.commit()
    return schedule_service.serialize_session(session, conflicts)


@router.get("/schedule", response_model=ScheduleOut)
async def get_schedule(
    from_at: datetime = Query(alias="from"),
    to_at: datetime = Query(alias="to"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScheduleOut:
    if to_at <= from_at:
        raise APIError(400, "error.invalid_range")
    sessions = await schedule_service.list_schedule(db, user.id, from_at, to_at)
    return ScheduleOut(
        sessions=[schedule_service.serialize_session(item) for item in sessions]
    )


@router.patch("/sessions/{session_id}", response_model=SessionOut)
async def update_session(
    session_id: uuid.UUID,
    payload: SessionUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SessionOut:
    session = await schedule_service.get_owned_session(db, user.id, session_id)
    session, conflicts = await schedule_service.update_session(db, session, payload)
    await db.commit()
    return schedule_service.serialize_session(session, conflicts)


@router.delete("/sessions/{session_id}", status_code=204)
async def delete_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    session = await schedule_service.get_owned_session(db, user.id, session_id)
    await schedule_service.delete_session(db, session)
    await db.commit()
