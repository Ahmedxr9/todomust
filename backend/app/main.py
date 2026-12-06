from contextlib import asynccontextmanager, suppress

from fastapi import Depends, FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.db import get_db
from app.core.i18n import APIError, resolve_locale, translate


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = None
    if get_settings().run_reminder_dispatcher:
        import asyncio

        from app.worker import run_forever

        task = asyncio.create_task(run_forever())
    try:
        yield
    finally:
        if task is not None:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix=settings.api_prefix)

    @app.exception_handler(APIError)
    async def api_error_handler(request: Request, exc: APIError) -> JSONResponse:
        locale = resolve_locale(request.headers.get("accept-language"))
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": translate(exc.key, locale, **exc.params),
                "code": exc.key,
            },
            headers=exc.headers or None,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        locale = resolve_locale(request.headers.get("accept-language"))
        errors = [error for error in exc.errors() if error.get("ctx") is None]
        return JSONResponse(
            status_code=422,
            content={
                "detail": translate("error.validation", locale),
                "code": "error.validation",
                "errors": jsonable_encoder(errors),
            },
        )

    @app.get("/health", tags=["system"], response_model=None)
    async def health(db: AsyncSession = Depends(get_db)) -> JSONResponse:
        try:
            await db.execute(text("SELECT 1"))
            healthy = True
        except Exception:  # noqa: BLE001 - health must never raise
            healthy = False
        payload = {
            "status": "ok" if healthy else "unavailable",
            "database": "up" if healthy else "down",
        }
        return JSONResponse(status_code=200 if healthy else 503, content=payload)

    return app


app = create_app()
