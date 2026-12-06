from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.common import Page

NotificationStatus = Literal["PENDING", "SENT", "EXPIRED", "CANCELLED"]
EmailStatus = Literal["SKIPPED", "SENT", "FAILED"]


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID | None
    status: NotificationStatus
    channel: str
    title: str
    body: str
    scheduled_for: datetime
    sent_at: datetime | None
    read_at: datetime | None
    muted: bool
    email_status: EmailStatus | None
    created_at: datetime


class NotificationPage(Page[NotificationOut]):
    unread_count: int


class NotificationPreferences(BaseModel):
    in_app: bool = True
    email: bool = False


class NotificationPreferencesUpdate(BaseModel):
    in_app: bool | None = None
    email: bool | None = None
