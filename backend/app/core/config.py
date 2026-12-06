from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "TodoMust"
    environment: str = "development"
    api_prefix: str = "/api/v1"

    database_url: str = (
        "postgresql+asyncpg://todomust:todomust@localhost:5432/todomust"
    )

    jwt_secret: str = "dev-secret-change-me-use-32-bytes-minimum"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    refresh_cookie_name: str = "refresh_token"
    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    admin_email: str = "admin@todomust.dev"
    admin_password: str = "admin12345"
    admin_name: str = "Administrator"

    seed_demo_user: bool = True
    demo_email: str = "demo@todomust.dev"
    demo_password: str = "demo12345"
    demo_name: str = "Demo User"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    default_locale: str = "en"
    supported_locales: tuple[str, ...] = ("en", "ru")

    # Reminders and email
    reminder_lead_minutes: int = 30
    reminder_poll_seconds: int = 30
    run_reminder_dispatcher: bool = False
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_from: str = "TodoMust <no-reply@todomust.dev>"
    smtp_use_tls: bool = False
    smtp_username: str | None = None
    smtp_password: str | None = None

    # Contact form abuse limits
    contact_rate_limit: int = 5
    contact_rate_window_seconds: int = 600

    # Reports
    report_max_days: int = 366

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
