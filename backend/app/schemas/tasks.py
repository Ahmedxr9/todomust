from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["study", "work", "sport", "personal"]
Priority = Literal["low", "normal", "high"]
TaskStatus = Literal["TODO", "IN_PROGRESS", "DONE", "CANCELLED"]


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    category: Category
    priority: Priority = "normal"
    estimated_minutes: int | None = Field(default=None, gt=0, le=100000)


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    category: Category | None = None
    priority: Priority | None = None
    status: TaskStatus | None = None
    estimated_minutes: int | None = Field(default=None, gt=0, le=100000)


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    description: str | None
    category: Category
    priority: Priority
    status: TaskStatus
    estimated_minutes: int | None
    created_at: datetime
    completed_at: datetime | None
