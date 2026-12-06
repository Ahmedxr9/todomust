from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.deps import require_admin
from app.models.user import User
from app.schemas.auth import Role, Status, UserOut
from app.schemas.common import Page
from app.schemas.tasks import TaskOut
from app.schemas.users import PasswordResetRequest, UserUpdate
from app.services import audit as audit_service
from app.services import auth as auth_service
from app.services import tasks as task_service
from app.services import users as user_service

router = APIRouter(prefix="/admin/users", tags=["admin-users"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.get("", response_model=Page[UserOut])
async def list_users(
    search: str | None = None,
    role: Role | None = None,
    status: Status | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Page[UserOut]:
    items, total = await user_service.list_users(
        db, search=search, role=role, status=status, page=page, page_size=page_size
    )
    return Page[UserOut](
        items=[UserOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> User:
    target = await user_service.get_user_or_404(db, user_id)

    if payload.role is not None and payload.role != target.role:
        await user_service.set_role(db, target, payload.role)
        await audit_service.record(
            db,
            actor=admin,
            action="user.role",
            entity="user",
            entity_id=target.id,
            ip=_ip(request),
        )

    if payload.status is not None and payload.status != target.status:
        await user_service.set_status(db, target, payload.status, admin)
        action = "user.block" if payload.status == "BLOCKED" else "user.unblock"
        if payload.status == "BLOCKED":
            await auth_service.revoke_all_user_tokens(db, target.id)
        await audit_service.record(
            db,
            actor=admin,
            action=action,
            entity="user",
            entity_id=target.id,
            ip=_ip(request),
        )

    await db.commit()
    await db.refresh(target)
    return target


@router.post("/{user_id}/reset-password", status_code=204)
async def reset_password(
    user_id: uuid.UUID,
    payload: PasswordResetRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    target = await user_service.get_user_or_404(db, user_id)
    await user_service.reset_password(db, target, payload.password)
    await auth_service.revoke_all_user_tokens(db, target.id)
    await audit_service.record(
        db,
        actor=admin,
        action="user.password_reset",
        entity="user",
        entity_id=target.id,
        ip=_ip(request),
    )
    await db.commit()


@router.get("/{user_id}/tasks", response_model=Page[TaskOut])
async def admin_list_user_tasks(
    user_id: uuid.UUID,
    request: Request,
    status: str | None = None,
    category: str | None = None,
    q: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> Page[TaskOut]:
    await user_service.get_user_or_404(db, user_id)
    items, total = await task_service.list_tasks(
        db,
        user_id,
        status=status,
        category=category,
        q=q,
        page=page,
        page_size=page_size,
    )
    try:
        await audit_service.record(
            db,
            actor=admin,
            action="user.tasks.read",
            entity="user",
            entity_id=user_id,
            ip=_ip(request),
        )
        await db.commit()
    except Exception:  # noqa: BLE001 - audit of reads must not break the read
        await db.rollback()
    return Page[TaskOut](
        items=[TaskOut.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )
