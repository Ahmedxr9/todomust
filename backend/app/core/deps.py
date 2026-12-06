from __future__ import annotations

import uuid

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.i18n import APIError, resolve_locale
from app.core.security import decode_access_token
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_locale(request: Request) -> str:
    return resolve_locale(request.headers.get("accept-language"))


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise APIError(401, "error.unauthorized")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise APIError(401, "error.invalid_token") from exc

    user = await db.get(User, user_id)
    if user is None:
        raise APIError(401, "error.invalid_token")
    if user.status != "ACTIVE":
        raise APIError(401, "error.account_blocked")
    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "ADMIN":
        raise APIError(403, "error.forbidden")
    return user
