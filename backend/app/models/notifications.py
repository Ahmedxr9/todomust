from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin

NOTIFICATION_STATUSES = ("PENDING", "SENT", "EXPIRED", "CANCELLED")
EMAIL_STATUSES = ("SKIPPED", "SENT", "FAILED")

DEFAULT_NOTIFICATION_PREFS = {"in_app": True, "email": False}


def normalize_prefs(raw: dict | None) -> dict[str, bool]:
    prefs = dict(DEFAULT_NOTIFICATION_PREFS)
    if isinstance(raw, dict):
        for key in ("in_app", "email"):
            if key in raw:
                prefs[key] = bool(raw[key])
    return prefs


class Notification(TimestampMixin, Base):
    """A durable reminder for a planned session."""

    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(16), default="PENDING", nullable=False)
    channel: Mapped[str] = mapped_column(String(16), default="IN_APP", nullable=False)
    title: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    body: Mapped[str] = mapped_column(Text, default="", nullable=False)
    scheduled_for: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    muted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    email_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    email_error: Mapped[str | None] = mapped_column(String(255), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "status in ('PENDING', 'SENT', 'EXPIRED', 'CANCELLED')",
            name="ck_notifications_status",
        ),
        CheckConstraint(
            "email_status is null or email_status in ('SKIPPED', 'SENT', 'FAILED')",
            name="ck_notifications_email_status",
        ),
        Index("ix_notifications_user_created", "user_id", "created_at"),
        Index("ix_notifications_due", "status", "scheduled_for"),
        Index("ix_notifications_session", "session_id"),
    )
