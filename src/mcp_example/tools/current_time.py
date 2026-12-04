"""Инструмент get_current_time."""

from __future__ import annotations

from datetime import datetime, timedelta
from datetime import timezone as dt_timezone
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ..config import get_settings
from ..errors import InvalidArgumentError
from ..logging_utils import log_tool_call
from ..models import CurrentTime
from .common import build_forecast_client, resolve_timezone

if TYPE_CHECKING:
    from mcp.server.fastmcp import FastMCP

TOOL_NAME = "get_current_time"
TOOL_DESCRIPTION = (
    "Текущее время в часовом поясе: принимает IANA-зону, например "
    "Europe/Moscow, или название города."
)


def format_utc_offset(seconds: int) -> str:
    """Преобразовать смещение в секундах в строку ±HH:MM."""

    sign = "+" if seconds >= 0 else "-"
    absolute = abs(seconds)
    hours, remainder = divmod(absolute, 3600)
    minutes = remainder // 60
    return f"{sign}{hours:02d}:{minutes:02d}"


async def get_current_time(timezone: str) -> CurrentTime:
    """Вернуть текущее время для часового пояса или города.

    Args:
        timezone: IANA-часовой пояс, например "Europe/Moscow", или город.

    Returns:
        CurrentTime: Pydantic-модель с зоной, локальным временем и смещением.
    """

    settings = get_settings()
    tz_name, location = await resolve_timezone(timezone, settings)

    if location is not None:
        info = await build_forecast_client(settings).time_info(location)
        tz_name = info.timezone
        offset_seconds = info.utc_offset_seconds
        local_dt = (datetime.now(dt_timezone.utc) + timedelta(seconds=offset_seconds)).replace(
            tzinfo=dt_timezone(timedelta(seconds=offset_seconds))
        )
    else:
        try:
            zone = ZoneInfo(tz_name)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise InvalidArgumentError(f"Unknown timezone: {timezone}") from exc

        local_dt = datetime.now(zone)
        offset = local_dt.utcoffset()
        offset_seconds = int(offset.total_seconds()) if offset is not None else 0

    return CurrentTime(
        timezone=tz_name,
        datetime=local_dt.isoformat(timespec="seconds"),
        utc_offset=format_utc_offset(offset_seconds),
    )


def register(mcp: FastMCP) -> None:
    """Зарегистрировать инструмент в FastMCP."""

    mcp.tool(name=TOOL_NAME, description=TOOL_DESCRIPTION)(
        log_tool_call(get_current_time)
    )


__all__ = [
    "TOOL_DESCRIPTION",
    "TOOL_NAME",
    "format_utc_offset",
    "get_current_time",
    "register",
]
