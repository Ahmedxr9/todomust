from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

CATEGORIES = ("study", "work", "sport", "personal")
PRIORITIES = ("low", "normal", "high")
TASK_STATUSES = ("TODO", "IN_PROGRESS", "DONE", "CANCELLED")
SESSION_STATUSES = ("PLANNED", "DONE", "MISSED")


class Task(TimestampMixin, Base):
    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(16), nullable=False)
    priority: Mapped[str] = mapped_column(String(8), default="normal", nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="TODO", nullable=False)
    estimated_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    sessions: Mapped[list[PlannedSession]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "category in ('study', 'work', 'sport', 'personal')",
            name="ck_tasks_category",
        ),
        CheckConstraint(
            "priority in ('low', 'normal', 'high')", name="ck_tasks_priority"
        ),
        CheckConstraint(
            "status in ('TODO', 'IN_PROGRESS', 'DONE', 'CANCELLED')",
            name="ck_tasks_status",
        ),
        CheckConstraint(
            "estimated_minutes is null or estimated_minutes > 0",
            name="ck_tasks_estimate",
        ),
        Index("ix_tasks_user_status", "user_id", "status"),
        Index("ix_tasks_user_created", "user_id", "created_at"),
    )


class PlannedSession(TimestampMixin, Base):
    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    task_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actual_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="PLANNED", nullable=False)

    task: Mapped[Task] = relationship(back_populates="sessions")

    __table_args__ = (
        CheckConstraint("end_at > start_at", name="ck_sessions_range"),
        CheckConstraint(
            "status in ('PLANNED', 'DONE', 'MISSED')", name="ck_sessions_status"
        ),
        CheckConstraint(
            "actual_minutes is null or actual_minutes >= 0",
            name="ck_sessions_actual",
        ),
        Index("ix_sessions_user_start", "user_id", "start_at"),
        Index("ix_sessions_task", "task_id"),
    )
