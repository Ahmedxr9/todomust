from __future__ import annotations

import csv
import io
import uuid
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import translate
from app.models.reports import Report
from app.models.task import PlannedSession, Task
from app.models.user import User

INJECTION_PREFIXES = ("=", "+", "-", "@")
UTF8_BOM = b"\xef\xbb\xbf"


def guard(value: object) -> str:
    if value is None:
        return ""
    text = str(value)
    if text.startswith(INJECTION_PREFIXES):
        return f"'{text}"
    return text


def _when(value: datetime | None) -> str:
    if value is None:
        return ""
    return value.isoformat()


def _day_bounds(from_date: date, to_date: date) -> tuple[datetime, datetime]:
    start = datetime.combine(from_date, time.min, tzinfo=UTC)
    end = datetime.combine(to_date + timedelta(days=1), time.min, tzinfo=UTC)
    return start, end


def _write(rows: list[list[str]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerows(rows)
    return UTF8_BOM + buffer.getvalue().encode("utf-8")


async def tasks_csv(
    db: AsyncSession,
    user_id: uuid.UUID,
    from_date: date,
    to_date: date,
    locale: str,
) -> bytes:
    start, end = _day_bounds(from_date, to_date)
    tasks = (
        await db.execute(
            select(Task)
            .where(
                Task.user_id == user_id,
                Task.created_at >= start,
                Task.created_at < end,
            )
            .order_by(Task.created_at)
        )
    ).scalars()
    rows = [
        [
            translate("csv.tasks.title", locale),
            translate("csv.tasks.category", locale),
            translate("csv.tasks.priority", locale),
            translate("csv.tasks.status", locale),
            translate("csv.tasks.estimate", locale),
            translate("csv.tasks.created", locale),
            translate("csv.tasks.completed", locale),
        ]
    ]
    for task in tasks:
        rows.append(
            [
                guard(task.title),
                translate(f"csv.category.{task.category}", locale),
                translate(f"csv.priority.{task.priority}", locale),
                translate(f"csv.status.{task.status}", locale),
                guard(task.estimated_minutes if task.estimated_minutes is not None else ""),
                guard(_when(task.created_at)),
                guard(_when(task.completed_at)),
            ]
        )
    return _write(rows)


async def sessions_csv(
    db: AsyncSession,
    user_id: uuid.UUID,
    from_date: date,
    to_date: date,
    locale: str,
) -> bytes:
    start, end = _day_bounds(from_date, to_date)
    sessions = list(
        (
            await db.execute(
                select(PlannedSession)
                .where(
                    PlannedSession.user_id == user_id,
                    PlannedSession.start_at < end,
                    PlannedSession.end_at > start,
                )
                .order_by(PlannedSession.start_at)
            )
        ).scalars()
    )
    rows = [
        [
            translate("csv.sessions.task", locale),
            translate("csv.sessions.category", locale),
            translate("csv.sessions.start", locale),
            translate("csv.sessions.end", locale),
            translate("csv.sessions.status", locale),
            translate("csv.sessions.planned", locale),
            translate("csv.sessions.actual", locale),
        ]
    ]
    task_ids = {session.task_id for session in sessions}
    titles: dict[uuid.UUID, tuple[str, str]] = {}
    if task_ids:
        for task_id, title, category in await db.execute(
            select(Task.id, Task.title, Task.category).where(Task.id.in_(task_ids))
        ):
            titles[task_id] = (title, category)

    for session in sessions:
        title, category = titles.get(session.task_id, ("", "study"))
        planned = max(0, round((session.end_at - session.start_at).total_seconds() / 60))
        rows.append(
            [
                guard(title),
                translate(f"csv.category.{category}", locale),
                guard(_when(session.start_at)),
                guard(_when(session.end_at)),
                translate(f"csv.session_status.{session.status}", locale),
                guard(planned),
                guard(session.actual_minutes if session.actual_minutes is not None else ""),
            ]
        )
    return _write(rows)


async def record_export(
    db: AsyncSession,
    *,
    requester: User,
    target_user_id: uuid.UUID,
    report_type: str,
    from_date: date,
    to_date: date,
    locale: str,
) -> Report:
    start, end = _day_bounds(from_date, to_date)
    report = Report(
        requester_id=requester.id,
        target_user_id=target_user_id,
        type=report_type,
        from_at=start,
        to_at=end,
        locale=locale,
    )
    db.add(report)
    await db.flush()
    return report
