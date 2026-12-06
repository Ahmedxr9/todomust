from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.i18n import translate
from app.models.base import utcnow
from app.models.notifications import Notification, normalize_prefs
from app.models.task import PlannedSession, Task
from app.models.user import User
from app.services import email as email_service


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def reminder_time(start_at: datetime) -> datetime:
    return _aware(start_at) - timedelta(minutes=get_settings().reminder_lead_minutes)


async def _pending_for_session(
    db: AsyncSession, session_id: uuid.UUID
) -> Notification | None:
    result = await db.execute(
        select(Notification).where(
            Notification.session_id == session_id,
            Notification.status == "PENDING",
        )
    )
    return result.scalars().first()


async def schedule_reminder(
    db: AsyncSession, session: PlannedSession, task_title: str
) -> Notification | None:
    """Create or move the pending reminder for a planned session."""

    scheduled_for = reminder_time(session.start_at)
    if scheduled_for <= utcnow():
        await cancel_reminder(db, session.id)
        return None

    notification = await _pending_for_session(db, session.id)
    if notification is None:
        notification = Notification(
            user_id=session.user_id,
            session_id=session.id,
            status="PENDING",
            channel="IN_APP",
            title=task_title,
            body="",
            scheduled_for=scheduled_for,
        )
        db.add(notification)
    else:
        notification.scheduled_for = scheduled_for
    await db.flush()
    return notification


async def cancel_reminder(db: AsyncSession, session_id: uuid.UUID) -> None:
    await db.execute(
        delete(Notification).where(
            Notification.session_id == session_id,
            Notification.status == "PENDING",
        )
    )
    await db.flush()


async def list_inbox(
    db: AsyncSession,
    user_id: uuid.UUID,
    *,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Notification], int, int]:
    conditions = [Notification.user_id == user_id, Notification.status == "SENT"]
    total = await db.scalar(
        select(func.count(Notification.id)).where(*conditions)
    )
    result = await db.execute(
        select(Notification)
        .where(*conditions)
        .order_by(Notification.sent_at.desc(), Notification.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    unread = await db.scalar(
        select(func.count(Notification.id)).where(
            *conditions,
            Notification.read_at.is_(None),
            Notification.muted.is_(False),
        )
    )
    return list(result.scalars().all()), int(total or 0), int(unread or 0)


async def get_owned_notification(
    db: AsyncSession, user_id: uuid.UUID, notification_id: uuid.UUID
) -> Notification:
    from app.core.i18n import APIError

    notification = await db.get(Notification, notification_id)
    if notification is None or notification.user_id != user_id:
        raise APIError(404, "error.not_found")
    return notification


def mark_read(notification: Notification) -> Notification:
    if notification.read_at is None:
        notification.read_at = utcnow()
    return notification


async def mark_all_read(db: AsyncSession, user_id: uuid.UUID) -> int:
    result = await db.execute(
        update(Notification)
        .where(
            Notification.user_id == user_id,
            Notification.status == "SENT",
            Notification.read_at.is_(None),
        )
        .values(read_at=utcnow())
    )
    return int(result.rowcount or 0)


def preferences(user: User) -> dict[str, bool]:
    return normalize_prefs(user.notification_prefs)


def update_preferences(user: User, values: dict[str, bool]) -> dict[str, bool]:
    prefs = preferences(user)
    prefs.update({key: value for key, value in values.items() if value is not None})
    user.notification_prefs = dict(prefs)
    return prefs


async def process_due(
    db: AsyncSession, *, now: datetime | None = None, limit: int = 50
) -> int:
    """Deliver every reminder that is due. Returns the number processed."""

    moment = _aware(now) if now is not None else utcnow()
    statement = (
        select(Notification)
        .where(
            Notification.status == "PENDING",
            Notification.scheduled_for <= moment,
        )
        .order_by(Notification.scheduled_for)
        .limit(limit)
    )
    if db.get_bind().dialect.name == "postgresql":
        statement = statement.with_for_update(skip_locked=True)

    result = await db.execute(statement)
    due = list(result.scalars().all())
    if not due:
        return 0

    for notification in due:
        session = None
        if notification.session_id is not None:
            session = (
                await db.execute(
                    select(PlannedSession)
                    .where(PlannedSession.id == notification.session_id)
                    .options(selectinload(PlannedSession.task))
                )
            ).scalar_one_or_none()

        if session is None or _aware(session.start_at) <= moment:
            notification.status = "EXPIRED"
            continue

        user = await db.get(User, notification.user_id)
        if user is None:
            notification.status = "CANCELLED"
            continue

        task: Task | None = session.task
        task_title = task.title if task is not None else notification.title
        start_display = email_service.format_start(session.start_at, user.locale)
        notification.title = translate(
            "notification.reminder.title", user.locale, task_title=task_title
        )
        notification.body = translate(
            "notification.reminder.body", user.locale, start=start_display
        )
        notification.status = "SENT"
        notification.sent_at = moment

        prefs = preferences(user)
        notification.muted = not prefs["in_app"]
        if not prefs["email"]:
            notification.email_status = "SKIPPED"
        else:
            try:
                await email_service.send_reminder(
                    user, task_title, session.start_at
                )
                notification.email_status = "SENT"
                notification.email_error = None
            except Exception as exc:  # noqa: BLE001 - delivery must not break the row
                notification.email_status = "FAILED"
                notification.email_error = str(exc)[:255]

    await db.commit()
    return len(due)
