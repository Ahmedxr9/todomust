from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.tasks import Category

SessionStatus = Literal["PLANNED", "DONE", "MISSED"]


class SessionCreate(BaseModel):
    start_at: datetime
    end_at: datetime

    @model_validator(mode="after")
    def check_range(self) -> SessionCreate:
        if self.end_at <= self.start_at:
            raise ValueError("end_at must be after start_at")
        return self


class SessionUpdate(BaseModel):
    start_at: datetime | None = None
    end_at: datetime | None = None
    status: SessionStatus | None = None
    actual_minutes: int | None = Field(default=None, ge=0, le=100000)

    @model_validator(mode="after")
    def check_range(self) -> SessionUpdate:
        if self.start_at is not None and self.end_at is not None:
            if self.end_at <= self.start_at:
                raise ValueError("end_at must be after start_at")
        return self


class SessionConflict(BaseModel):
    session_id: uuid.UUID
    task_title: str
    start_at: datetime
    end_at: datetime


class SessionOut(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    task_title: str
    category: Category
    start_at: datetime
    end_at: datetime
    actual_minutes: int | None
    status: SessionStatus
    overlaps: list[SessionConflict] = Field(default_factory=list)


class ScheduleOut(BaseModel):
    sessions: list[SessionOut]
