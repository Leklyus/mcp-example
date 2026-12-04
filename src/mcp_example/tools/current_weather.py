"""Инструмент get_current_weather."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..config import get_settings
from ..logging_utils import log_tool_call
from ..models import CurrentWeather
from .common import build_forecast_client, resolve_city

if TYPE_CHECKING:
    from mcp.server.fastmcp import FastMCP

TOOL_NAME = "get_current_weather"
TOOL_DESCRIPTION = (
    "Текущая погода в городе: температура в °C, скорость ветра в км/ч "
    "и текстовое описание условий."
)


async def get_current_weather(city: str) -> CurrentWeather:
    """Вернуть текущую погоду для указанного города.

    Args:
        city: Название города, например "Moscow" или "Берлин".

    Returns:
        CurrentWeather: Pydantic-модель с температурой, ветром и условиями.
    """

    settings = get_settings()
    location = await resolve_city(city, settings)
    return await build_forecast_client(settings).current(location)


def register(mcp: FastMCP) -> None:
    """Зарегистрировать инструмент в FastMCP."""

    mcp.tool(name=TOOL_NAME, description=TOOL_DESCRIPTION)(
        log_tool_call(get_current_weather)
    )


__all__ = ["TOOL_DESCRIPTION", "TOOL_NAME", "get_current_weather", "register"]
