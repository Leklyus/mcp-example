"""Тесты настроек."""

from __future__ import annotations

from mcp_example.config import Settings, get_settings, reset_settings

ENV_VARS = (
    "OPEN_METEO_GEOCODING_URL",
    "OPEN_METEO_FORECAST_URL",
    "HTTP_TIMEOUT",
    "CACHE_TTL",
    "DEFAULT_LANGUAGE",
    "LOG_LEVEL",
)


def test_defaults(monkeypatch) -> None:
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)

    settings = Settings(_env_file=None)

    assert settings.open_meteo_geocoding_url == "https://geocoding-api.open-meteo.com/v1"
    assert settings.open_meteo_forecast_url == "https://api.open-meteo.com/v1"
    assert settings.http_timeout == 15.0
    assert settings.cache_ttl == 600.0
    assert settings.default_language == "ru"
    assert settings.log_level == "INFO"


def test_env_override(monkeypatch) -> None:
    monkeypatch.setenv("HTTP_TIMEOUT", "5")
    monkeypatch.setenv("CACHE_TTL", "60")
    monkeypatch.setenv("DEFAULT_LANGUAGE", "en")

    settings = Settings(_env_file=None)

    assert settings.http_timeout == 5.0
    assert settings.cache_ttl == 60.0
    assert settings.default_language == "en"


def test_get_settings_is_cached() -> None:
    reset_settings()
    first = get_settings()
    second = get_settings()

    assert first is second
