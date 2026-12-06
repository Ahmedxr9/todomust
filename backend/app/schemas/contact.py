from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.common import Page

ContactStatus = Literal["NEW", "READ", "REPLIED"]


class ContactCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=10, max_length=5000)


class ContactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    subject: str
    body: str
    status: ContactStatus
    created_at: datetime


class ContactStatusUpdate(BaseModel):
    status: ContactStatus


class ContactPage(Page[ContactOut]):
    pass
