"""Настройки MCP-сервера mcp-example."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация сервера, читаемая из переменных окружения и .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    open_meteo_geocoding_url: str = Field(
        default="https://geocoding-api.open-meteo.com/v1",
        description="Базовый URL геокодирования Open-Meteo",
    )
    open_meteo_forecast_url: str = Field(
        default="https://api.open-meteo.com/v1",
        description="Базовый URL прогнозов Open-Meteo",
    )
    http_timeout: float = Field(
        default=15.0,
        gt=0,
        description="Таймаут HTTP-запросов в секундах",
    )
    cache_ttl: float = Field(
        default=600.0,
        ge=0,
        description="Время жизни кеша геокодирования в секундах",
    )
    default_language: str = Field(
        default="ru",
        description="Язык названий городов в ответе геокодера",
    )
    log_level: str = Field(
        default="INFO",
        description="Уровень логирования",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Вернуть singleton-настройки приложения."""

    return Settings()


def reset_settings() -> None:
    """Сбросить кеш настроек, используется в тестах."""

    get_settings.cache_clear()
