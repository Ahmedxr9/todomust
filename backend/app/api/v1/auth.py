from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.i18n import APIError, resolve_locale
from app.models.user import User
from app.schemas.auth import (
    LocaleUpdate,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_refresh_cookie(response: Response, raw_refresh: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=raw_refresh,
        max_age=settings.refresh_token_days * 24 * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path=f"{settings.api_prefix}/auth",
    )


@router.post("/register", response_model=UserOut, status_code=201)
async def register(
    payload: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    locale = payload.locale or resolve_locale(request.headers.get("accept-language"))
    user = await auth_service.create_user(
        db,
        email=str(payload.email),
        password=payload.password,
        display_name=payload.display_name,
        locale=locale,
    )
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    user = await auth_service.authenticate(db, str(payload.email), payload.password)
    access_token, raw_refresh, expires_in = await auth_service.issue_tokens(db, user)
    await db.commit()
    _set_refresh_cookie(response, raw_refresh)
    return TokenResponse(access_token=access_token, expires_in=expires_in)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: Request, response: Response, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    if not raw_refresh:
        raise APIError(401, "error.refresh_missing")
    _, access_token, new_refresh, expires_in = await auth_service.rotate_refresh_token(
        db, raw_refresh
    )
    await db.commit()
    _set_refresh_cookie(response, new_refresh)
    return TokenResponse(access_token=access_token, expires_in=expires_in)


@router.post("/logout", status_code=204)
async def logout(
    request: Request, response: Response, db: AsyncSession = Depends(get_db)
) -> None:
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    if raw_refresh:
        await auth_service.revoke_refresh_token(db, raw_refresh)
        await db.commit()
    response.delete_cookie(
        settings.refresh_cookie_name, path=f"{settings.api_prefix}/auth"
    )


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)) -> User:
    return user


@router.patch("/me/locale", response_model=UserOut)
async def update_locale(
    payload: LocaleUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    user.locale = payload.locale
    await db.commit()
    await db.refresh(user)
    return user
