from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import APIError
from app.models.base import utcnow
from app.models.task import Task
from app.models.user import User
from app.schemas.tasks import TaskCreate, TaskUpdate

_UPDATABLE_FIELDS = ("title", "description", "category", "priority", "estimated_minutes")


async def create_task(db: AsyncSession, user: User, data: TaskCreate) -> Task:
    task = Task(
        user_id=user.id,
        title=data.title.strip(),
        description=data.description,
        category=data.category,
        priority=data.priority,
        estimated_minutes=data.estimated_minutes,
        status="TODO",
    )
    db.add(task)
    await db.flush()
    return task


async def list_tasks(
    db: AsyncSession,
    user_id: uuid.UUID,
    *,
    status: str | None = None,
    category: str | None = None,
    q: str | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Task], int]:
    conditions = [Task.user_id == user_id]
    if status:
        conditions.append(Task.status == status)
    if category:
        conditions.append(Task.category == category)
    if q:
        pattern = f"%{q.strip().lower()}%"
        conditions.append(func.lower(Task.title).like(pattern))
    if created_from:
        conditions.append(Task.created_at >= created_from)
    if created_to:
        conditions.append(Task.created_at <= created_to)

    base = select(Task).where(*conditions)
    total = await db.scalar(select(func.count()).select_from(base.subquery()))
    result = await db.execute(
        base.order_by(Task.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(result.scalars().all()), int(total or 0)


async def get_owned_task(db: AsyncSession, user_id: uuid.UUID, task_id: uuid.UUID) -> Task:
    task = await db.get(Task, task_id)
    if task is None or task.user_id != user_id:
        raise APIError(404, "error.not_found")
    return task


async def get_task_for_admin(db: AsyncSession, task_id: uuid.UUID) -> Task:
    task = await db.get(Task, task_id)
    if task is None:
        raise APIError(404, "error.not_found")
    return task


def apply_update(task: Task, data: TaskUpdate) -> Task:
    payload = data.model_dump(exclude_unset=True)

    if "status" in payload and payload["status"] is not None:
        new_status = payload["status"]
        if new_status != task.status:
            task.completed_at = utcnow() if new_status == "DONE" else None
            task.status = new_status

    for field in _UPDATABLE_FIELDS:
        if field in payload:
            value = payload[field]
            if field == "title" and value is not None:
                value = value.strip()
            setattr(task, field, value)

    return task


async def update_task(db: AsyncSession, task: Task, data: TaskUpdate) -> Task:
    apply_update(task, data)
    await db.flush()
    return task


async def delete_task(db: AsyncSession, task: Task) -> None:
    await db.delete(task)
    await db.flush()
