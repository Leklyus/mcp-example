"""Pydantic-модели запросов и ответов mcp-example."""

from __future__ import annotations

from pydantic import BaseModel, Field


class Location(BaseModel):
    """Результат геокодирования города."""

    name: str = Field(description="Название города")
    latitude: float = Field(description="Широта")
    longitude: float = Field(description="Долгота")
    timezone: str = Field(default="UTC", description="IANA-часовой пояс города")
    country: str | None = Field(default=None, description="Страна")


class CurrentWeather(BaseModel):
    """Ответ инструмента get_current_weather."""

    city: str = Field(description="Название города")
    temp_c: float = Field(description="Температура воздуха, °C")
    wind_kmh: float = Field(description="Скорость ветра, км/ч")
    condition: str = Field(description="Текстовое описание погоды")


class DayForecast(BaseModel):
    """Один день прогноза."""

    date: str = Field(description="Дата в формате YYYY-MM-DD")
    temp_min: float = Field(description="Минимальная температура, °C")
    temp_max: float = Field(description="Максимальная температура, °C")


class DailyForecast(BaseModel):
    """Ответ инструмента get_forecast."""

    city: str = Field(description="Название города")
    days: list[DayForecast] = Field(description="Список дней прогноза")


class TimezoneInfo(BaseModel):
    """Сведения о часовом поясе из ответа forecast API."""

    timezone: str = Field(description="IANA-часовой пояс")
    utc_offset_seconds: int = Field(description="Смещение от UTC в секундах")


class CurrentTime(BaseModel):
    """Ответ инструмента get_current_time."""

    timezone: str = Field(description="IANA-часовой пояс")
    datetime: str = Field(description="Локальные дата и время в ISO 8601")
    utc_offset: str = Field(description="Смещение от UTC в формате ±HH:MM")
