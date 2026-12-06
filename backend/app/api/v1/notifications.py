from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.notifications import (
    NotificationOut,
    NotificationPage,
    NotificationPreferences,
    NotificationPreferencesUpdate,
)
from app.services import notifications as notification_service

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=NotificationPage)
async def list_notifications(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationPage:
    items, total, unread = await notification_service.list_inbox(
        db, user.id, page=page, page_size=page_size
    )
    return NotificationPage(
        items=[NotificationOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        unread_count=unread,
    )


@router.patch("/{notification_id}/read", response_model=NotificationOut)
async def mark_read(
    notification_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationOut:
    notification = await notification_service.get_owned_notification(
        db, user.id, notification_id
    )
    notification_service.mark_read(notification)
    await db.commit()
    await db.refresh(notification)
    return NotificationOut.model_validate(notification)


@router.post("/read-all")
async def mark_all_read(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    updated = await notification_service.mark_all_read(db, user.id)
    await db.commit()
    return {"updated": updated}


@router.get("/preferences", response_model=NotificationPreferences)
async def get_preferences(
    user: User = Depends(get_current_user),
) -> NotificationPreferences:
    return NotificationPreferences(**notification_service.preferences(user))


@router.patch("/preferences", response_model=NotificationPreferences)
async def update_preferences(
    payload: NotificationPreferencesUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationPreferences:
    prefs = notification_service.update_preferences(
        user, payload.model_dump(exclude_unset=True)
    )
    await db.commit()
    await db.refresh(user)
    return NotificationPreferences(**prefs)
