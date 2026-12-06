from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.i18n import APIError
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.base import utcnow
from app.models.user import RefreshToken, User


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email.strip().lower()))
    return result.scalar_one_or_none()


async def create_user(
    db: AsyncSession,
    *,
    email: str,
    password: str,
    display_name: str = "",
    locale: str = "en",
    role: str = "USER",
    status: str = "ACTIVE",
) -> User:
    normalized = email.strip().lower()
    if await get_user_by_email(db, normalized) is not None:
        raise APIError(409, "error.email_taken")

    user = User(
        email=normalized,
        password_hash=hash_password(password),
        display_name=display_name.strip() or normalized.split("@")[0],
        role=role,
        status=status,
        locale=locale,
    )
    db.add(user)
    await db.flush()
    return user


async def authenticate(db: AsyncSession, email: str, password: str) -> User:
    user = await get_user_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        raise APIError(401, "error.invalid_credentials")
    if user.status != "ACTIVE":
        raise APIError(403, "error.account_blocked")
    user.last_login_at = utcnow()
    await db.flush()
    return user


async def issue_tokens(db: AsyncSession, user: User) -> tuple[str, str, int]:
    settings = get_settings()
    access_token, expires_in = create_access_token(user.id, user.role)
    raw_refresh, refresh_hash = generate_refresh_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=refresh_hash,
            expires_at=utcnow() + timedelta(days=settings.refresh_token_days),
        )
    )
    await db.flush()
    return access_token, raw_refresh, expires_in


async def rotate_refresh_token(db: AsyncSession, raw_refresh: str) -> tuple[User, str, str, int]:
    token_hash = hash_refresh_token(raw_refresh)
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    stored = result.scalar_one_or_none()
    if stored is None or stored.revoked_at is not None:
        raise APIError(401, "error.refresh_invalid")
    if _aware(stored.expires_at) <= utcnow():
        raise APIError(401, "error.refresh_invalid")

    user = await db.get(User, stored.user_id)
    if user is None or user.status != "ACTIVE":
        raise APIError(401, "error.refresh_invalid")

    stored.revoked_at = utcnow()
    await db.flush()
    access_token, new_refresh, expires_in = await issue_tokens(db, user)
    return user, access_token, new_refresh, expires_in


async def revoke_refresh_token(db: AsyncSession, raw_refresh: str) -> None:
    token_hash = hash_refresh_token(raw_refresh)
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )
    stored = result.scalar_one_or_none()
    if stored is not None and stored.revoked_at is None:
        stored.revoked_at = utcnow()
        await db.flush()


async def revoke_all_user_tokens(db: AsyncSession, user_id: uuid.UUID) -> None:
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None)
        )
    )
    now = utcnow()
    for token in result.scalars():
        token.revoked_at = now
    await db.flush()
