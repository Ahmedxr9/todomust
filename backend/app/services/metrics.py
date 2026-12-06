from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import PlannedSession, Task
from app.models.user import User
from app.schemas.monitoring import MetricsOut


def _bounds(from_date: date, to_date: date) -> tuple[datetime, datetime]:
    start = datetime.combine(from_date, time.min, tzinfo=UTC)
    end = datetime.combine(to_date + timedelta(days=1), time.min, tzinfo=UTC)
    return start, end


async def metrics(
    db: AsyncSession, from_date: date, to_date: date
) -> MetricsOut:
    start, end = _bounds(from_date, to_date)

    row = (
        await db.execute(
            select(
                func.count(User.id),
                func.coalesce(func.sum(case((User.role == "ADMIN", 1), else_=0)), 0),
                func.coalesce(func.sum(case((User.role == "USER", 1), else_=0)), 0),
                func.coalesce(
                    func.sum(case((User.status == "ACTIVE", 1), else_=0)), 0
                ),
                func.coalesce(
                    func.sum(case((User.status == "BLOCKED", 1), else_=0)), 0
                ),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                (User.created_at >= start) & (User.created_at < end),
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                (User.last_login_at >= start)
                                & (User.last_login_at < end),
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ),
            )
        )
    ).one()

    tasks_created = await db.scalar(
        select(func.count(Task.id)).where(
            Task.created_at >= start, Task.created_at < end
        )
    )
    session_row = (
        await db.execute(
            select(
                func.count(PlannedSession.id),
                func.coalesce(
                    func.sum(case((PlannedSession.status == "DONE", 1), else_=0)), 0
                ),
            ).where(
                PlannedSession.start_at >= start,
                PlannedSession.start_at < end,
            )
        )
    ).one()

    planned = int(session_row[0] or 0)
    completed = int(session_row[1] or 0)
    return MetricsOut(
        from_date=from_date,
        to_date=to_date,
        total_accounts=int(row[0] or 0),
        admins=int(row[1] or 0),
        users=int(row[2] or 0),
        active_accounts=int(row[3] or 0),
        blocked_accounts=int(row[4] or 0),
        new_registrations=int(row[5] or 0),
        active_users=int(row[6] or 0),
        tasks_created=int(tasks_created or 0),
        sessions_planned=planned,
        sessions_completed=completed,
        completion_rate=round(completed / planned, 4) if planned else 0.0,
    )
