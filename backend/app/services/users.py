from __future__ import annotations

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import APIError
from app.models.user import User
from app.schemas.auth import Role, Status


async def list_users(
    db: AsyncSession,
    *,
    search: str | None = None,
    role: str | None = None,
    status: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[User], int]:
    conditions = []
    if search:
        pattern = f"%{search.strip().lower()}%"
        conditions.append(
            or_(func.lower(User.email).like(pattern), func.lower(User.display_name).like(pattern))
        )
    if role:
        conditions.append(User.role == role)
    if status:
        conditions.append(User.status == status)

    base = select(User)
    if conditions:
        base = base.where(*conditions)
    total = await db.scalar(select(func.count()).select_from(base.subquery()))
    result = await db.execute(
        base.order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(result.scalars().all()), int(total or 0)


async def count_active_admins(db: AsyncSession) -> int:
    return int(
        await db.scalar(
            select(func.count(User.id)).where(
                User.role == "ADMIN", User.status == "ACTIVE"
            )
        )
        or 0
    )


async def get_user_or_404(db: AsyncSession, user_id: uuid.UUID) -> User:
    user = await db.get(User, user_id)
    if user is None:
        raise APIError(404, "error.not_found")
    return user


async def set_status(db: AsyncSession, target: User, status: str, actor: User) -> User:
    if target.id == actor.id and status == "BLOCKED":
        raise APIError(400, "error.cannot_block_self")
    if target.role == "ADMIN" and target.status == "ACTIVE" and status == "BLOCKED":
        if await count_active_admins(db) <= 1:
            raise APIError(400, "error.last_admin")
    target.status = status
    await db.flush()
    return target


async def set_role(db: AsyncSession, target: User, role: Role) -> User:
    if target.role == "ADMIN" and role == "USER" and target.status == "ACTIVE":
        if await count_active_admins(db) <= 1:
            raise APIError(400, "error.last_admin")
    target.role = role
    await db.flush()
    return target


async def reset_password(db: AsyncSession, target: User, password: str) -> None:
    from app.core.security import hash_password

    target.password_hash = hash_password(password)
    await db.flush()


__all__ = [
    "Status",
    "count_active_admins",
    "get_user_or_404",
    "list_users",
    "reset_password",
    "set_role",
    "set_status",
]
