from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.i18n import APIError, resolve_locale, translate


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")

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

    @app.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
