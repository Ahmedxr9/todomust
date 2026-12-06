from app.core.config import Settings


def test_settings_load_from_environment(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "from-env")
    monkeypatch.setenv("ACCESS_TOKEN_MINUTES", "30")
    monkeypatch.setenv("CORS_ORIGINS", "http://a.test, http://b.test")

    settings = Settings(_env_file=None)

    assert settings.jwt_secret == "from-env"
    assert settings.access_token_minutes == 30
    assert settings.cors_origin_list == ["http://a.test", "http://b.test"]


def test_settings_defaults():
    settings = Settings(_env_file=None)
    assert settings.api_prefix == "/api/v1"
    assert "en" in settings.supported_locales
    assert settings.admin_email.endswith("@todomust.dev")
