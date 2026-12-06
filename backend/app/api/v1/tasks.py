from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import get_current_user, require_admin
from app.models.user import User
from app.schemas.common import Page
from app.schemas.tasks import (
    Category,
    TaskCreate,
    TaskOut,
    TaskStatus,
    TaskUpdate,
)
from app.services import audit as audit_service
from app.services import tasks as task_service

router = APIRouter(prefix="/tasks", tags=["tasks"])
admin_router = APIRouter(prefix="/admin/tasks", tags=["admin-tasks"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("", response_model=TaskOut, status_code=201)
async def create_task(
    payload: TaskCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = await task_service.create_task(db, user, payload)
    await db.commit()
    await db.refresh(task)
    return TaskOut.model_validate(task)


@router.get("", response_model=Page[TaskOut])
async def list_tasks(
    status: TaskStatus | None = None,
    category: Category | None = None,
    q: str | None = None,
    created_from: datetime | None = None,
    created_to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Page[TaskOut]:
    items, total = await task_service.list_tasks(
        db,
        user.id,
        status=status,
        category=category,
        q=q,
        created_from=created_from,
        created_to=created_to,
        page=page,
        page_size=page_size,
    )
    return Page[TaskOut](
        items=[TaskOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = await task_service.get_owned_task(db, user.id, task_id)
    return TaskOut.model_validate(task)


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: uuid.UUID,
    payload: TaskUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = await task_service.get_owned_task(db, user.id, task_id)
    await task_service.update_task(db, task, payload)
    await db.commit()
    await db.refresh(task)
    return TaskOut.model_validate(task)


@router.delete("/{task_id}", status_code=204)
async def delete_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    task = await task_service.get_owned_task(db, user.id, task_id)
    await task_service.delete_task(db, task)
    await db.commit()


@admin_router.get("/{task_id}", response_model=TaskOut)
async def admin_get_task(
    task_id: uuid.UUID,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = await task_service.get_task_for_admin(db, task_id)
    try:
        await audit_service.record(
            db,
            actor=admin,
            action="task.admin.read",
            entity="task",
            entity_id=task.id,
            ip=_ip(request),
        )
        await db.commit()
    except Exception:  # noqa: BLE001 - audit of reads must not break the read
        await db.rollback()
        task = await task_service.get_task_for_admin(db, task_id)
    return TaskOut.model_validate(task)


@admin_router.patch("/{task_id}", response_model=TaskOut)
async def admin_update_task(
    task_id: uuid.UUID,
    payload: TaskUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = await task_service.get_task_for_admin(db, task_id)
    await task_service.update_task(db, task, payload)
    await audit_service.record(
        db,
        actor=admin,
        action="task.admin.update",
        entity="task",
        entity_id=task.id,
        ip=_ip(request),
    )
    await db.commit()
    await db.refresh(task)
    return TaskOut.model_validate(task)


@admin_router.delete("/{task_id}", status_code=204)
async def admin_delete_task(
    task_id: uuid.UUID,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    task = await task_service.get_task_for_admin(db, task_id)
    await task_service.delete_task(db, task)
    await audit_service.record(
        db,
        actor=admin,
        action="task.admin.delete",
        entity="task",
        entity_id=task.id,
        ip=_ip(request),
    )
    await db.commit()
