from __future__ import annotations

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.task import PlannedSession, Task
from tests.helpers import make_user


async def test_invalid_task_category_is_rejected_by_database(session_factory):
    user = await make_user(session_factory)

    async with session_factory() as session:
        session.add(
            Task(
                user_id=user.id,
                title="Invalid",
                category="cooking",
                priority="normal",
                status="TODO",
            )
        )
        with pytest.raises(IntegrityError):
            await session.commit()


async def test_invalid_session_range_is_rejected_by_database(session_factory):
    user = await make_user(session_factory)

    async with session_factory() as session:
        task = Task(
            user_id=user.id,
            title="Valid",
            category="study",
            priority="normal",
            status="TODO",
        )
        session.add(task)
        await session.flush()
        session.add(
            PlannedSession(
                user_id=user.id,
                task_id=task.id,
                start_at=task.created_at,
                end_at=task.created_at,
                status="PLANNED",
            )
        )
        with pytest.raises(IntegrityError):
            await session.commit()


async def test_invalid_session_status_is_rejected_by_database(session_factory):
    user = await make_user(session_factory)

    async with session_factory() as session:
        task = Task(
            user_id=user.id,
            title="Valid",
            category="study",
            priority="normal",
            status="TODO",
        )
        session.add(task)
        await session.flush()
        session.add(
            PlannedSession(
                user_id=user.id,
                task_id=task.id,
                start_at=task.created_at,
                end_at=task.created_at,
                status="ARCHIVED",
            )
        )
        with pytest.raises(IntegrityError):
            await session.commit()
