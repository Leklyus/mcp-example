"""Регистрация MCP-инструментов mcp-example."""

from __future__ import annotations

from typing import TYPE_CHECKING

from . import current_time, current_weather, forecast

if TYPE_CHECKING:
    from mcp.server.fastmcp import FastMCP

TOOL_NAMES: tuple[str, ...] = (
    current_weather.TOOL_NAME,
    forecast.TOOL_NAME,
    current_time.TOOL_NAME,
)


def register_tools(mcp: FastMCP) -> None:
    """Подключить все инструменты к экземпляру FastMCP."""

    current_weather.register(mcp)
    forecast.register(mcp)
    current_time.register(mcp)


__all__ = ["TOOL_NAMES", "register_tools"]
