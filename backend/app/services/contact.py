from __future__ import annotations

import time
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.i18n import APIError
from app.models.base import utcnow
from app.models.contact import ContactMessage
from app.schemas.contact import ContactCreate

_hits: dict[str, list[float]] = {}


def reset_rate_limits() -> None:
    _hits.clear()


def check_rate_limit(source: str) -> None:
    settings = get_settings()
    now = time.monotonic()
    window = settings.contact_rate_window_seconds
    bucket = [hit for hit in _hits.get(source, []) if now - hit < window]
    if len(bucket) >= settings.contact_rate_limit:
        _hits[source] = bucket
        raise APIError(
            429,
            "error.too_many_requests",
            headers={"Retry-After": str(window)},
        )
    bucket.append(now)
    _hits[source] = bucket


async def submit(
    db: AsyncSession, payload: ContactCreate, source: str
) -> ContactMessage:
    check_rate_limit(source)
    message = ContactMessage(
        name=payload.name.strip(),
        email=str(payload.email),
        subject=payload.subject.strip(),
        body=payload.body.strip(),
        status="NEW",
    )
    db.add(message)
    await db.flush()
    return message


async def list_messages(
    db: AsyncSession,
    *,
    status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[ContactMessage], int]:
    conditions = []
    if status:
        conditions.append(ContactMessage.status == status)
    total = await db.scalar(
        select(func.count(ContactMessage.id)).where(*conditions)
    )
    rows = await db.execute(
        select(ContactMessage)
        .where(*conditions)
        .order_by(ContactMessage.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(rows.scalars().all()), int(total or 0)


async def get_message(db: AsyncSession, message_id: uuid.UUID) -> ContactMessage:
    message = await db.get(ContactMessage, message_id)
    if message is None:
        raise APIError(404, "error.not_found")
    return message


def change_status(message: ContactMessage, status: str) -> ContactMessage:
    message.status = status
    message.handled_at = utcnow()
    return message
