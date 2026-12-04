"""Инструмент get_forecast."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..config import get_settings
from ..errors import InvalidArgumentError
from ..logging_utils import log_tool_call
from ..models import DailyForecast
from .common import build_forecast_client, resolve_city

if TYPE_CHECKING:
    from mcp.server.fastmcp import FastMCP

TOOL_NAME = "get_forecast"
TOOL_DESCRIPTION = (
    "Прогноз погоды на N дней: дата, минимальная и максимальная "
    "температура для указанного города."
)

MIN_DAYS = 1
MAX_DAYS = 16


async def get_forecast(city: str, days: int = 3) -> DailyForecast:
    """Вернуть прогноз погоды для города на заданное число дней.

    Args:
        city: Название города.
        days: Количество дней прогноза от 1 до 16, по умолчанию 3.

    Returns:
        DailyForecast: Pydantic-модель со списком дней прогноза.
    """

    if days < MIN_DAYS or days > MAX_DAYS:
        raise InvalidArgumentError(
            f"days must be between {MIN_DAYS} and {MAX_DAYS}, got {days}"
        )

    settings = get_settings()
    location = await resolve_city(city, settings)
    return await build_forecast_client(settings).daily(location, days)


def register(mcp: FastMCP) -> None:
    """Зарегистрировать инструмент в FastMCP."""

    mcp.tool(name=TOOL_NAME, description=TOOL_DESCRIPTION)(
        log_tool_call(get_forecast)
    )


__all__ = [
    "MAX_DAYS",
    "MIN_DAYS",
    "TOOL_DESCRIPTION",
    "TOOL_NAME",
    "get_forecast",
    "register",
]
