from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.i18n import APIError
from app.models.task import CATEGORIES, PlannedSession, Task
from app.schemas.analytics import (
    CategoryMinutes,
    CategoryOut,
    CategoryTime,
    PeriodCounts,
    SummaryOut,
    TimeOut,
    TrendBucket,
    TrendOut,
)

ONE_DAY = timedelta(days=1)


def day_start(value: date) -> datetime:
    return datetime.combine(value, time.min, tzinfo=UTC)


def range_bounds(from_date: date, to_date: date) -> tuple[datetime, datetime]:
    if to_date < from_date:
        raise APIError(400, "error.invalid_range")
    days = (to_date - from_date).days + 1
    if days > get_settings().report_max_days:
        raise APIError(422, "error.range_too_long")
    return day_start(from_date), day_start(to_date + ONE_DAY)


def _as_date(value: object) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def _counts(planned: int, completed: int) -> PeriodCounts:
    rate = round(completed / planned, 4) if planned else 0.0
    return PeriodCounts(planned=planned, completed=completed, completion_rate=rate)


async def _period_counts(
    db: AsyncSession, user_id: uuid.UUID, start: datetime, end: datetime
) -> PeriodCounts:
    row = (
        await db.execute(
            select(
                func.count(PlannedSession.id),
                func.coalesce(
                    func.sum(case((PlannedSession.status == "DONE", 1), else_=0)), 0
                ),
            ).where(
                PlannedSession.user_id == user_id,
                PlannedSession.start_at >= start,
                PlannedSession.start_at < end,
            )
        )
    ).one()
    return _counts(int(row[0] or 0), int(row[1] or 0))


async def _streak_days(db: AsyncSession, user_id: uuid.UUID, today: date) -> int:
    rows = await db.execute(
        select(func.date(PlannedSession.start_at))
        .where(
            PlannedSession.user_id == user_id,
            PlannedSession.status == "DONE",
        )
        .group_by(func.date(PlannedSession.start_at))
        .order_by(func.date(PlannedSession.start_at).desc())
    )
    completed = {_as_date(row[0]) for row in rows if row[0] is not None}
    cursor = today if today in completed else today - ONE_DAY
    streak = 0
    while cursor in completed:
        streak += 1
        cursor -= ONE_DAY
    return streak


async def summary(db: AsyncSession, user_id: uuid.UUID) -> SummaryOut:
    today = datetime.now(UTC).date()
    today_start = day_start(today)
    week_start = day_start(today - timedelta(days=today.weekday()))
    tomorrow = today_start + ONE_DAY

    today_counts = await _period_counts(db, user_id, today_start, tomorrow)
    week_counts = await _period_counts(db, user_id, week_start, tomorrow)
    return SummaryOut(
        today=today_counts,
        week=week_counts,
        streak_days=await _streak_days(db, user_id, today),
    )


async def completion_trend(
    db: AsyncSession, user_id: uuid.UUID, from_date: date, to_date: date
) -> TrendOut:
    start, end = range_bounds(from_date, to_date)
    rows = await db.execute(
        select(
            func.date(PlannedSession.start_at),
            func.count(PlannedSession.id),
            func.coalesce(
                func.sum(case((PlannedSession.status == "DONE", 1), else_=0)), 0
            ),
        )
        .where(
            PlannedSession.user_id == user_id,
            PlannedSession.start_at >= start,
            PlannedSession.start_at < end,
        )
        .group_by(func.date(PlannedSession.start_at))
        .order_by(func.date(PlannedSession.start_at))
    )
    found = {_as_date(row[0]): (int(row[1] or 0), int(row[2] or 0)) for row in rows}
    buckets: list[TrendBucket] = []
    cursor = from_date
    while cursor <= to_date:
        planned, completed = found.get(cursor, (0, 0))
        buckets.append(
            TrendBucket(date=cursor, planned=planned, completed=completed)
        )
        cursor += ONE_DAY
    return TrendOut(buckets=buckets)


async def category_distribution(
    db: AsyncSession, user_id: uuid.UUID, from_date: date, to_date: date
) -> CategoryOut:
    start, end = range_bounds(from_date, to_date)
    rows = await db.execute(
        select(
            Task.category,
            func.coalesce(func.sum(PlannedSession.actual_minutes), 0),
        )
        .join(PlannedSession, PlannedSession.task_id == Task.id)
        .where(
            PlannedSession.user_id == user_id,
            PlannedSession.status == "DONE",
            PlannedSession.start_at >= start,
            PlannedSession.start_at < end,
        )
        .group_by(Task.category)
    )
    totals = {row[0]: int(row[1] or 0) for row in rows}
    return CategoryOut(
        categories=[
            CategoryMinutes(category=category, minutes=totals.get(category, 0))
            for category in CATEGORIES
        ]
    )


async def planned_vs_actual(
    db: AsyncSession, user_id: uuid.UUID, from_date: date, to_date: date
) -> TimeOut:
    start, end = range_bounds(from_date, to_date)
    rows = await db.execute(
        select(
            Task.category,
            PlannedSession.start_at,
            PlannedSession.end_at,
            PlannedSession.actual_minutes,
            PlannedSession.status,
        )
        .join(PlannedSession, PlannedSession.task_id == Task.id)
        .where(
            PlannedSession.user_id == user_id,
            PlannedSession.start_at >= start,
            PlannedSession.start_at < end,
        )
    )

    planned_total = 0
    actual_total = 0
    missing_actual = 0
    by_category: dict[str, list[int]] = {category: [0, 0] for category in CATEGORIES}

    for category, start_at, end_at, actual_minutes, status in rows:
        planned = max(0, round((end_at - start_at).total_seconds() / 60))
        planned_total += planned
        by_category.setdefault(category, [0, 0])[0] += planned
        if status == "DONE":
            if actual_minutes is None:
                missing_actual += 1
            else:
                actual_total += actual_minutes
                by_category[category][1] += actual_minutes

    return TimeOut(
        planned_minutes=planned_total,
        actual_minutes=actual_total,
        difference=actual_total - planned_total,
        missing_actual=missing_actual,
        by_category=[
            CategoryTime(
                category=category,
                planned_minutes=values[0],
                actual_minutes=values[1],
            )
            for category, values in by_category.items()
        ],
    )
