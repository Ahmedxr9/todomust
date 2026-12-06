from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.core.i18n import resolve_locale, translate
from app.models.user import User
from app.schemas.common import Message
from app.schemas.contact import (
    ContactCreate,
    ContactOut,
    ContactPage,
    ContactStatus,
    ContactStatusUpdate,
)
from app.services import contact as contact_service

router = APIRouter(prefix="/contact", tags=["contact"])
admin_router = APIRouter(prefix="/admin/contact-messages", tags=["admin-contact"])


@router.post("", response_model=Message, status_code=201)
async def submit_contact(
    payload: ContactCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Message:
    source = request.client.host if request.client else "unknown"
    await contact_service.submit(db, payload, source)
    await db.commit()
    locale = resolve_locale(request.headers.get("accept-language"))
    return Message(detail=translate("contact.received", locale), code="contact.received")


@admin_router.get("", response_model=ContactPage)
async def list_messages(
    status: ContactStatus | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> ContactPage:
    items, total = await contact_service.list_messages(
        db, status=status, page=page, page_size=page_size
    )
    return ContactPage(
        items=[ContactOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@admin_router.get("/{message_id}", response_model=ContactOut)
async def read_message(
    message_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> ContactOut:
    message = await contact_service.get_message(db, message_id)
    if message.status == "NEW":
        contact_service.change_status(message, "READ")
        await db.commit()
        await db.refresh(message)
    return ContactOut.model_validate(message)


@admin_router.patch("/{message_id}", response_model=ContactOut)
async def update_status(
    message_id: uuid.UUID,
    payload: ContactStatusUpdate,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> ContactOut:
    message = await contact_service.get_message(db, message_id)
    contact_service.change_status(message, payload.status)
    await db.commit()
    await db.refresh(message)
    return ContactOut.model_validate(message)
